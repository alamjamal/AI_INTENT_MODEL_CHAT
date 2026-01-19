import React, { useState, useEffect, useRef } from 'react';
import {
    Box,
    Paper,
    Typography,
    TextField,
    Button,
    Stack,
    Avatar,
    Chip,
} from '@mui/material';
import SmartToyIcon from '@mui/icons-material/SmartToy';
import SendIcon from '@mui/icons-material/Send';
import dayjs from 'dayjs';

// Local Python API URL
const API_URL = 'http://localhost:5001/parse';
// Real Backend API URL
const BACKEND_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:4000/api/v1';

const AIChatBot = () => {
    // STATE
    const [messages, setMessages] = useState([]);
    const [inputValue, setInputValue] = useState('');
    const [isLoading, setIsLoading] = useState(false);

    // Core State Machine
    const [currentStep, setCurrentStep] = useState('GREETING');

    // Data Store for the current booking flow
    const [bookingData, setBookingData] = useState({
        doctor: null,
        clinic: null,
        hospital: null,           // NEW: For hospital flow
        visitDate: null,
        patientDetails: {},
        availableClinics: [],
        availableHospitals: [],   // NEW: For hospital selection
        availableDoctors: []      // NEW: For doctor selection from hospital
    });

    const messagesEndRef = useRef(null);

    // --- UTILS ---
    const scrollToBottom = () => messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    useEffect(() => scrollToBottom(), [messages]);

    const addBotMessage = (text, options = []) => {
        setMessages(prev => [...prev, { type: 'bot', text, options }]);
    };

    const addUserMessage = (text) => {
        setMessages(prev => [...prev, { type: 'user', text }]);
    };

    // Show clinic notification if available
    const addNotificationMessage = (clinic) => {
        if (clinic && clinic.notification) {
            addBotMessage(`📢 ${clinic.notification}`);
        }
    };

    // Get day name (offset: 0 = today, 1 = tomorrow)
    const getDayName = (offset = 0) => {
        const days = ['sunday', 'monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday'];
        const date = new Date();
        date.setDate(date.getDate() + offset);
        return days[date.getDay()];
    };

    const hasInitialized = useRef(false);

    // --- INITIALIZATION ---
    useEffect(() => {
        if (hasInitialized.current) return;
        hasInitialized.current = true;

        addBotMessage(
            "Hello! 👋 Welcome to ByApp AI.\nI can help you find doctors and book appointments.\n\nTry saying: 'I want to book Dr Rajesh' or 'Find a hospital'"
        );
    }, []);

    // --- MAIN HANDLER ---
    const handleSend = async (manualText = null) => {
        const textToSend = manualText || inputValue.trim();
        if (!textToSend && !manualText) return;

        if (!manualText) {
            setInputValue('');
            addUserMessage(textToSend);
        }

        setIsLoading(true);

        try {
            // 1. NLU CALL
            const response = await fetch(API_URL, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ text: textToSend }),
            });
            if (!response.ok) throw new Error('AI Service Unreachable');

            const aiData = await response.json();
            const { intent, entities, confidence } = aiData;
            console.log("AI State:", currentStep, "Intent:", intent, "Conf:", confidence, "Entities:", entities);

            // 2. STATE MACHINE
            await processState(currentStep, intent, entities, textToSend, confidence);

        } catch (error) {
            console.error('Chat Error:', error);
            addBotMessage("❌ Sorry, I'm having trouble connecting to my brain. Please try again.");
        } finally {
            setIsLoading(false);
        }
    };

    // --- STATE MACHINE ---
    const processState = async (step, intent, entities, text, confidence) => {
        const lowerText = text.toLowerCase();

        // 1. PRIORITY: STATE-SPECIFIC CHECK (Prevents "Cancel" from overriding valid selections)

        // Clinic Selection (Doctor flow)
        if (step === 'SELECT_CLINIC') {
            const selectedClinic = findListMatch(text, bookingData.availableClinics, 'clinicName', intent);
            if (selectedClinic) {
                setBookingData(prev => ({ ...prev, clinic: selectedClinic }));
                addNotificationMessage(selectedClinic); // Show clinic notification
                await checkScheduleAndAskDate(selectedClinic.clinicName || 'Clinic');
                return;
            }
        }

        // Hospital Selection
        if (step === 'SELECT_HOSPITAL') {
            const selectedHospital = findListMatch(text, bookingData.availableHospitals, 'name', intent);
            if (selectedHospital) {
                setBookingData(prev => ({ ...prev, hospital: selectedHospital }));
                await fetchHospitalDoctors(selectedHospital);
                return;
            }
        }

        // Doctor Selection (Hospital flow)
        if (step === 'SELECT_HOSPITAL_DOCTOR') {
            const selectedDoctor = findListMatch(text, bookingData.availableDoctors, 'name', intent);
            if (selectedDoctor) {
                setBookingData(prev => ({ ...prev, doctor: selectedDoctor }));
                await checkScheduleAndAskDate(bookingData.hospital?.name || 'Hospital');
                return;
            }
        }

        // Doctor Selection (Multiple doctors from search)
        if (step === 'SELECT_DOCTOR') {
            const selectedDoctor = findListMatch(text, bookingData.availableDoctors, 'name', intent);
            if (selectedDoctor) {
                // Fetch this doctor's clinics
                await searchDoctor(selectedDoctor.name || selectedDoctor.id);
                return;
            }
        }

        // Date Selection
        if (step === 'SELECT_DATE') {
            const date = resolveDate(text, intent);
            if (date) {
                setBookingData(prev => ({ ...prev, visitDate: date }));
                setCurrentStep('ASK_NAME');
                addBotMessage("Great! Let's get your details. What is your **Full Name**?");
                return;
            }
        }

        if (step === 'DOCTOR_FOUND_CONFIRM') {
            if (lowerText.includes('yes') || lowerText.includes('book') || lowerText.includes('haa') || intent === 'confirm_booking') {
                setCurrentStep('ASK_NAME');
                addBotMessage("Great! Let's get your details. What is your **Full Name**?");
                return;
            }
        }

        // 2. GLOBAL CANCEL - Works from ANY state
        // Check both intent and common cancel phrases in text
        const cancelPhrases = ['cancel', 'cancle', 'close', 'band', 'ruko', 'nahi chahiye', 'nahi chaiye', 'rehne do', 'chhodo', 'mat karo'];
        const hasCancelPhrase = cancelPhrases.some(phrase => lowerText.includes(phrase));

        if (intent === 'cancel' || hasCancelPhrase) {
            resetFlow();
            return;
        }

        // 3. REMAINING LOGIC
        switch (step) {
            case 'GREETING':
            case 'DOCTOR_SEARCH_INPUT':
            case 'HOSPITAL_SEARCH_INPUT':
                // Schedule Inquiry Intent
                if (intent === 'ask_schedule') {
                    // API now extracts doctor name via NER
                    const name = entities?.doctor?.name;
                    if (name) {
                        await showDoctorSchedule(name);
                    } else {
                        setCurrentStep('SCHEDULE_DOCTOR_INPUT');
                        addBotMessage("Sure, I can check the schedule. **Which doctor's schedule** would you like to see?");
                    }
                }
                // Search Logic - Use NER-extracted entities from API
                else if (entities?.doctor?.name) {
                    await searchDoctor(entities.doctor.name);
                } else if (entities?.hospital?.name) {
                    await searchHospital(entities.hospital.name);
                } else if (intent === 'choose_doctor') {
                    setCurrentStep('DOCTOR_SEARCH_INPUT');
                    addBotMessage("Please type the **Doctor's Name**.");
                } else if (intent === 'choose_hospital') {
                    setCurrentStep('HOSPITAL_SEARCH_INPUT');
                    addBotMessage("Please type the **Hospital Name**.");
                } else {
                    // Fallback: In specific input states, use raw text
                    if (step === 'DOCTOR_SEARCH_INPUT') {
                        await searchDoctor(entities?.doctor?.name || text.trim());
                    }
                    else if (step === 'HOSPITAL_SEARCH_INPUT') {
                        await searchHospital(entities?.hospital?.name || text.trim());
                    }
                    else addBotMessage("I can help you book. Try 'Book Dr. Smith' or 'Find Test Hospital'.");
                }
                break;

            case 'SELECT_CLINIC':
                addBotMessage("I didn't quite get that. Please type the **Clinic Name** or say 'First one'.");
                break;

            case 'SELECT_HOSPITAL':
                addBotMessage("I didn't quite get that. Please type the **Hospital Name** or say 'First one'.");
                break;

            case 'SELECT_HOSPITAL_DOCTOR':
                addBotMessage("I didn't quite get that. Please type the **Doctor's Name** or say 'First one'.");
                break;

            case 'SCHEDULE_DOCTOR_INPUT':
                // User is providing doctor name for schedule inquiry
                {
                    const docName = entities?.doctor?.name || text;
                    await showDoctorSchedule(docName);
                }
                break;

            case 'SELECT_DATE':
                addBotMessage("Please say 'Today' or 'Tomorrow'.");
                break;

            // --- DETAILS COLLECTION ---
            // Global cancel check above handles all cancel phrases
            case 'ASK_NAME':
                if (text.length >= 2) {
                    setBookingData(prev => ({ ...prev, patientDetails: { ...prev.patientDetails, name: text } }));
                    setCurrentStep('ASK_MOBILE');
                    addBotMessage("What is your **Mobile Number**?");
                } else {
                    addBotMessage("Please enter a valid name.");
                }
                break;

            case 'ASK_MOBILE':
                {
                    const mob = entities?.mobile?.value || text.replace(/\D/g, '');
                    if (mob.length === 10) {
                        setBookingData(prev => ({ ...prev, patientDetails: { ...prev.patientDetails, mobile: mob } }));
                        setCurrentStep('ASK_AGE');
                        addBotMessage("What is your **Age**?");
                    } else {
                        addBotMessage("Please enter a valid 10-digit number.");
                    }
                }
                break;

            case 'ASK_AGE':
                {
                    const age = entities?.age?.value || parseInt(text);
                    if (age > 0 && age < 120) {
                        setBookingData(prev => ({ ...prev, patientDetails: { ...prev.patientDetails, age } }));
                        setCurrentStep('ASK_ADDRESS');
                        addBotMessage("Where do you live (City/Address)?");
                    } else {
                        addBotMessage("Please enter a valid age.");
                    }
                }
                break;

            case 'ASK_ADDRESS':
                if (text.length > 3) {
                    setBookingData(prev => ({ ...prev, patientDetails: { ...prev.patientDetails, address: text } }));
                    setCurrentStep('ASK_GENDER');
                    addBotMessage("What is your **Gender**? (Male/Female)", [
                        { label: 'Male', value: 'MALE' }, { label: 'Female', value: 'FEMALE' }
                    ]);
                } else {
                    addBotMessage("Please enter a valid address.");
                }
                break;

            case 'ASK_GENDER':
                {
                    const g = text.toLowerCase();
                    if (g.includes('male') || g.includes('female')) {
                        const gender = g.includes('female') ? 'FEMALE' : 'MALE';
                        await executeBooking({ ...bookingData.patientDetails, gender });
                    } else {
                        addBotMessage("Please select Male or Female.");
                    }
                }
                break;

            default:
                addBotMessage("System confused. Resetting.");
                resetFlow();
        }
    };

    // --- HELPER FUNCTIONS ---

    // Generic list matcher (works for clinics, hospitals, doctors)
    const findListMatch = (text, list, nameKey, intent) => {
        if (!list || list.length === 0) return null;
        const lowerText = text.toLowerCase().trim();

        // 1. Check index/ordinal
        if (intent === 'select_from_list' || /^\d+$/.test(lowerText) || lowerText.includes('one') || lowerText.includes('first')) {
            if (lowerText.includes('first') || lowerText.includes('1') || lowerText === '1') return list[0];
            if (lowerText.includes('second') || lowerText.includes('2') || lowerText === '2') return list[1];
            if (lowerText.includes('third') || lowerText.includes('3') || lowerText === '3') return list[2];
        }

        // 2. Token Intersection Match
        const userWords = lowerText.split(/\s+/).filter(w => w.length > 2 && !['the', 'and', 'clinic', 'hospital', 'mein', 'me', 'please', 'doctor', 'wala'].includes(w));

        return list.find(item => {
            const itemName = (item[nameKey] || item.name || '').toLowerCase();
            const itemAddr = (item.address || item.localAddress || '').toLowerCase();
            return userWords.some(w => itemName.includes(w) || itemAddr.includes(w));
        });
    };

    const resolveDate = (text, intent) => {
        const lower = text.toLowerCase();
        if (lower.includes('today') || lower.includes('aaj')) return dayjs().format('YYYY-MM-DD');
        if (lower.includes('tomorrow') || lower.includes('kal')) return dayjs().add(1, 'day').format('YYYY-MM-DD');
        return null;
    };

    const resetFlow = () => {
        setBookingData({ doctor: null, clinic: null, hospital: null, patientDetails: {}, availableClinics: [], availableHospitals: [], availableDoctors: [] });
        setCurrentStep('GREETING');
        addBotMessage("Okay, cancelled. How can I help?", [
            { label: 'Find a Doctor', value: 'DOCTOR' },
            { label: 'Find a Hospital', value: 'HOSPITAL' }
        ]);
    };

    // --- ACTION HANDLERS ---

    const searchDoctor = async (name) => {
        addBotMessage(`🔍 Searching for Dr. ${name}...`);
        try {
            const res = await fetch(`${BACKEND_BASE_URL}/appointment/search-doctor?text=${encodeURIComponent(name)}`);
            const data = await res.json();

            if (data.found && data.doctor) {
                const doc = data.doctor;
                const clinics = data.clinics || [];

                setBookingData(prev => ({ ...prev, doctor: doc, availableClinics: clinics }));

                if (clinics.length === 0) {
                    addBotMessage(`⚠️ Dr. ${doc.name} was found but has no active clinics listed.`);
                    resetFlow();
                } else if (clinics.length === 1) {
                    setBookingData(prev => ({ ...prev, clinic: clinics[0] }));
                    addBotMessage(`✅ Found **Dr. ${doc.name}** at **${clinics[0].clinicName}**.`);
                    addNotificationMessage(clinics[0]); // Show clinic notification
                    await checkScheduleAndAskDate(clinics[0].clinicName);
                } else {
                    setCurrentStep('SELECT_CLINIC');
                    const options = clinics.map((c, i) => ({
                        label: `${c.clinicName} (${c.localAddress || c.district})`,
                        value: c.id,
                        index: i + 1
                    }));
                    addBotMessage(
                        `✅ Found **Dr. ${doc.name}** at multiple clinics. Which one would you like?`,
                        options
                    );
                }
            }
            // Handle multiple doctors response
            else if (data.found && data.multiple && data.doctors?.length > 0) {
                setBookingData(prev => ({ ...prev, availableDoctors: data.doctors }));
                setCurrentStep('SELECT_DOCTOR');
                const options = data.doctors.map((d, i) => ({
                    label: `Dr. ${d.name} (${d.specialization || 'Specialist'})`,
                    value: d.id,
                    index: i + 1
                }));
                addBotMessage(
                    `Found multiple doctors matching "${name}". Which one?`,
                    options
                );
            }
            else {
                addBotMessage(`⚠️ Could not find Dr. ${name}. Try checking the spelling?`);
            }
        } catch (e) {
            console.error(e);
            addBotMessage("❌ Backend error searching for doctor.");
        }
    };

    const showDoctorSchedule = async (name) => {
        addBotMessage(`🕐 Checking schedule for Dr. ${name}...`);
        try {
            const res = await fetch(`${BACKEND_BASE_URL}/appointment/search-doctor?text=${encodeURIComponent(name)}`);
            const data = await res.json();

            if (data.found && data.doctor) {
                const doc = data.doctor;
                const clinics = data.clinics || [];

                if (clinics.length === 0) {
                    addBotMessage(`⚠️ Dr. ${doc.name} has no active clinics or schedules listed.`);
                } else {
                    // Format timings for each clinic
                    let scheduleText = `📅 **Dr. ${doc.name}** (${doc.specialization || 'Specialist'})\n\n`;

                    clinics.forEach((clinic, idx) => {
                        scheduleText += `🏥 **${clinic.clinicName}**\n`;
                        scheduleText += `📍 ${clinic.localAddress || clinic.district || 'Location not specified'}\n`;

                        // Parse timings object
                        const timings = clinic.timings || {};
                        const days = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday'];
                        const dayLabels = { monday: 'Mon', tuesday: 'Tue', wednesday: 'Wed', thursday: 'Thu', friday: 'Fri', saturday: 'Sat', sunday: 'Sun' };

                        let hasTimings = false;
                        days.forEach(day => {
                            if (timings[day] && !timings[day].isClosed) {
                                hasTimings = true;
                                const from = timings[day].from || 'N/A';
                                const to = timings[day].to || 'N/A';
                                scheduleText += `   ${dayLabels[day]}: ${from} - ${to}\n`;
                            }
                        });

                        if (!hasTimings) {
                            scheduleText += `   Timings: Contact clinic\n`;
                        }
                        scheduleText += '\n';
                    });

                    scheduleText += `Would you like to book an appointment?`;

                    // Store doctor for potential booking
                    setBookingData(prev => ({ ...prev, doctor: doc, availableClinics: clinics }));

                    addBotMessage(scheduleText, [
                        { label: 'Yes, Book Now', value: 'BOOK_THIS_DOC' }
                    ]);
                }
            } else {
                addBotMessage(`⚠️ Could not find Dr. ${name}. Try a different name?`);
            }
        } catch (e) {
            console.error(e);
            addBotMessage("❌ Backend error fetching schedule.");
        }
    };

    const searchHospital = async (name) => {
        addBotMessage(`🏥 Searching for ${name}...`);
        try {
            const res = await fetch(`${BACKEND_BASE_URL}/appointment/search-hospital?text=${encodeURIComponent(name)}`);
            const data = await res.json();

            // Handle both singular hospital and hospitals array
            const hospitals = data.hospitals || (data.hospital ? [data.hospital] : []);

            if (hospitals.length > 0) {
                setBookingData(prev => ({ ...prev, availableHospitals: hospitals }));

                if (hospitals.length === 1) {
                    // Auto-select single hospital
                    setBookingData(prev => ({ ...prev, hospital: hospitals[0] }));
                    await fetchHospitalDoctors(hospitals[0]);
                } else {
                    // Show list for selection
                    setCurrentStep('SELECT_HOSPITAL');
                    const options = hospitals.map((h, i) => ({
                        label: `${h.name} (${h.address || h.district})`,
                        value: h.id,
                        index: i + 1
                    }));
                    addBotMessage('Found the following hospitals:', options);
                }
            } else {
                addBotMessage(`⚠️ No hospital found for "${name}". Try a different name?`);
            }
        } catch (e) {
            console.error(e);
            addBotMessage("❌ Backend error searching for hospital.");
        }
    };

    const fetchHospitalDoctors = async (hospital) => {
        addBotMessage(`🏥 ${hospital.name}\nNow fetching available specialists...`);
        try {
            const res = await fetch(`${BACKEND_BASE_URL}/appointment/hospital-doctors?hospitalId=${hospital.id || hospital._id}`);
            const data = await res.json();

            if (data && data.doctors?.length > 0) {
                setBookingData(prev => ({ ...prev, availableDoctors: data.doctors }));
                setCurrentStep('SELECT_HOSPITAL_DOCTOR');

                const options = data.doctors.map((d, i) => ({
                    label: `Dr. ${d.name} (${d.specialization || 'Specialist'})`,
                    value: d.id,
                    index: i + 1
                }));
                addBotMessage('Which doctor would you like to book with?', options);
            } else {
                addBotMessage('⚠️ No doctors found at this hospital currently.');
                resetFlow();
            }
        } catch (e) {
            console.error(e);
            addBotMessage("❌ Backend error fetching hospital doctors.");
        }
    };

    const checkScheduleAndAskDate = async (locationName) => {
        // Display clinic schedule if available
        const clinic = bookingData.clinic;
        let scheduleText = `📅 **${locationName}**\n\n`;

        // Check today/tomorrow availability
        const todayDay = getDayName(0);
        const tomorrowDay = getDayName(1);
        let todayClosed = false;
        let tomorrowClosed = false;

        if (clinic && clinic.timings) {
            const dayLabels = { sunday: 'Sun', monday: 'Mon', tuesday: 'Tue', wednesday: 'Wed', thursday: 'Thu', friday: 'Fri', saturday: 'Sat' };

            scheduleText += `📍 ${clinic.localAddress || clinic.district || ''}\n\n`;
            scheduleText += `**🕐 Schedule:**\n`;

            // Check if today is closed
            const todayTimings = clinic.timings[todayDay];
            todayClosed = !todayTimings || todayTimings.isClosed || todayTimings.closed;

            // Check if tomorrow is closed
            const tomorrowTimings = clinic.timings[tomorrowDay];
            tomorrowClosed = !tomorrowTimings || tomorrowTimings.isClosed || tomorrowTimings.closed;

            // Display all timings
            let hasTimings = false;
            ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday'].forEach(day => {
                const timing = clinic.timings[day];
                if (timing && !timing.isClosed && !timing.closed) {
                    hasTimings = true;
                    const from = timing.from || timing.open || 'N/A';
                    const to = timing.to || timing.close || 'N/A';
                    const isToday = day === todayDay ? ' *(Today)*' : '';
                    const isTomorrow = day === tomorrowDay ? ' *(Tomorrow)*' : '';
                    scheduleText += `• ${dayLabels[day]}${isToday}${isTomorrow}: ${from} - ${to}\n`;
                }
            });

            if (!hasTimings) {
                scheduleText += `• Timings: Contact clinic\n`;
            }
            scheduleText += '\n';
        }

        scheduleText += `When would you like to book?`;

        // Build options with closed day handling
        const options = [];
        if (!todayClosed) {
            options.push({ label: `📅 Today (${dayjs().format('ddd, D MMM')})`, value: 'TODAY' });
        }
        if (!tomorrowClosed) {
            options.push({ label: `📅 Tomorrow (${dayjs().add(1, 'day').format('ddd, D MMM')})`, value: 'TOMORROW' });
        }

        // If both closed, show message
        if (options.length === 0) {
            scheduleText += `\n\n⚠️ Clinic is closed today and tomorrow. Please check back later.`;
            options.push({ label: '🔄 Start Over', value: 'RESTART' });
        }

        setCurrentStep('SELECT_DATE');
        addBotMessage(scheduleText, options);
    };

    const executeBooking = async (finalDetails) => {
        addBotMessage("⏳ Confirming your appointment...");

        // Determine if this is hospital flow or clinic flow
        const isHospitalFlow = !!bookingData.hospital;

        const payload = {
            doctorId: bookingData.doctor._id || bookingData.doctor.id,
            clinicId: isHospitalFlow ? null : (bookingData.clinic?._id || bookingData.clinic?.id),
            hospitalId: isHospitalFlow ? (bookingData.hospital._id || bookingData.hospital.id) : null,
            visitDate: bookingData.visitDate,
            name: finalDetails.name,
            mobile: finalDetails.mobile,
            age: finalDetails.age,
            gender: finalDetails.gender,
            address: finalDetails.address,
            isEmergency: false
        };

        try {
            const res = await fetch(`${BACKEND_BASE_URL}/appointment/book`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });
            const data = await res.json();

            if (res.ok) {
                const token = data.patient?.tokenNumber || data.tokenNumber || 'Confirmed';
                const location = isHospitalFlow ? bookingData.hospital.name : (bookingData.clinic?.clinicName || 'Clinic');
                const formattedDate = dayjs(bookingData.visitDate).format('ddd, D MMM YYYY');
                addBotMessage(
                    `🎉 **Appointment Booked!**\n\n🎫 Token Number: **#${token}**\n👨‍⚕️ Doctor: Dr. ${bookingData.doctor.name}\n🏥 Location: ${location}\n📅 Date: ${formattedDate}\n\nSee you soon! 🙏`,
                    [
                        { label: '🔄 Book Another Appointment', value: 'RESTART' }
                    ]
                );
                setCurrentStep('SUCCESS');
            } else {
                throw new Error(data.message || "Booking Failed");
            }
        } catch (e) {
            addBotMessage(`❌ Booking failed: ${e.message}`);
            setCurrentStep('GREETING');
        }
    };

    // --- RENDER ---
    const handleOptionClick = (opt) => {
        if (opt.value === 'RESTART') { resetFlow(); }
        else if (opt.value === 'DOCTOR') { setCurrentStep('DOCTOR_SEARCH_INPUT'); addBotMessage("Please enter the doctor's name."); }
        else if (opt.value === 'HOSPITAL') { setCurrentStep('HOSPITAL_SEARCH_INPUT'); addBotMessage("Please enter the hospital name."); }
        else if (opt.value === 'BOOK_THIS_DOC') {
            // User wants to book from schedule view - go to clinic selection if multiple
            if (bookingData.availableClinics?.length > 1) {
                setCurrentStep('SELECT_CLINIC');
                const options = bookingData.availableClinics.map((c, i) => ({
                    label: `${c.clinicName} (${c.localAddress || c.district})`,
                    value: c.id,
                    index: i + 1
                }));
                addBotMessage('Which clinic would you like to book at?', options);
            } else if (bookingData.availableClinics?.length === 1) {
                setBookingData(prev => ({ ...prev, clinic: bookingData.availableClinics[0] }));
                checkScheduleAndAskDate(bookingData.availableClinics[0].clinicName);
            }
        }
        else handleSend(opt.label);
    };

    const handleKeyPress = (e) => {
        if (e.key === 'Enter') handleSend();
    };

    return (
        <Paper elevation={0} sx={{ height: 480, display: 'flex', flexDirection: 'column', borderRadius: 4, overflow: 'hidden', bgcolor: '#f8f9fa' }}>
            {/* Header */}
            <Box sx={{ p: 2, background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)', color: 'white' }}>
                <Stack direction="row" alignItems="center" spacing={1.5}>
                    <Avatar sx={{ bgcolor: 'rgba(255,255,255,0.2)' }}><SmartToyIcon /></Avatar>
                    <Box>
                        <Typography variant="subtitle1" fontWeight={600}>ByApp AI</Typography>
                        <Typography variant="caption" sx={{ opacity: 0.9 }}>Smart Agent</Typography>
                    </Box>
                </Stack>
            </Box>

            {/* Messages */}
            <Box sx={{ flex: 1, overflowY: 'auto', p: 2, display: 'flex', flexDirection: 'column', gap: 2 }}>
                {messages.map((msg, idx) => (
                    <Box key={idx} sx={{ display: 'flex', justifyContent: msg.type === 'user' ? 'flex-end' : 'flex-start' }}>
                        <Stack sx={{ maxWidth: '85%' }}>
                            <Paper elevation={0} sx={{ p: 1.5, borderRadius: 2, bgcolor: msg.type === 'user' ? 'primary.main' : 'white', color: msg.type === 'user' ? 'white' : 'text.primary', boxShadow: 1 }}>
                                <Typography variant="body2" sx={{ whiteSpace: 'pre-wrap' }}>{msg.text}</Typography>
                            </Paper>
                            {msg.options && (
                                <Stack direction="row" flexWrap="wrap" gap={1} sx={{ mt: 1 }}>
                                    {msg.options.map((opt, i) => (
                                        <Chip key={i} label={opt.label} onClick={() => handleOptionClick(opt)} color="primary" variant="outlined" clickable sx={{ bgcolor: 'white' }} />
                                    ))}
                                </Stack>
                            )}
                        </Stack>
                    </Box>
                ))}
                {(isLoading) && <Typography variant="caption" sx={{ ml: 2, color: 'grey.500' }}>Thinking...</Typography>}
                <div ref={messagesEndRef} />
            </Box>

            {/* Input */}
            <Box sx={{ p: 2, bgcolor: 'white', borderTop: '1px solid #e0e0e0' }}>
                <Stack direction="row" spacing={1}>
                    <TextField
                        fullWidth size="small" placeholder="Type here..." value={inputValue}
                        onChange={(e) => setInputValue(e.target.value)}
                        onKeyPress={handleKeyPress}
                    />
                    <Button variant="contained" onClick={() => handleSend()}><SendIcon /></Button>
                </Stack>
            </Box>
        </Paper>
    );
};

export default AIChatBot;
