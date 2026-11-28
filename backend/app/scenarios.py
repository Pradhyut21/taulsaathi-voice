SCENARIOS = [
    {"id": "A", "name": "Paper at ₹20/kg", "locale": "en", "description": "Weigh paper and deduct the container.",
     "turns": ["Paper 25 kilo, dappa 2 kilo, rate 20 rupees.", "Confirm."], "expected": "₹460.00"},
    {"id": "B", "name": "Correct the rate", "locale": "en", "description": "Review how a correction changes the amount.",
     "turns": ["Paper 25 kilo, dappa 2 kilo, rate 20 rupees.", "No, rate 18 not 20.", "Confirm."], "expected": "₹414.00"},
    {"id": "C", "name": "Ask for missing fields", "locale": "en", "description": "Supply the container weight and rate separately.",
     "turns": ["Plastic 15 kilo.", "No container.", "Thirty rupees.", "Confirm."], "expected": "₹450.00"},
    {"id": "D", "name": "Resolve ₹15 or ₹50", "locale": "en", "description": "Two observed rates trigger a question before review.",
     "turns": ["Paper 25 kilo, dabba 2 kilo. Rate 15 or 50 rupees.", "Fifteen rupees.", "Confirm."], "expected": "₹345.00"},
    {"id": "E", "name": "Kannada and English", "locale": "kn", "description": "Use number words from Kannada with English units.",
     "turns": ["Paper ಇಪ್ಪತ್ತೈದು kilo, ಡಬ್ಬಾ ಎರಡು kilo, rate ಇಪ್ಪತ್ತು ರೂಪಾಯಿ.", "ಹೌದು, ಖಚಿತಪಡಿಸಿ."], "expected": "₹460.00"},
    {"id": "F", "name": "Hindi and English", "locale": "hi", "description": "Try a Hindi-English plastic transaction.",
     "turns": ["Plastic पंद्रह किलो, डब्बा एक किलो, rate तीस रुपये.", "हाँ, पक्का."], "expected": "₹420.00"},
    {"id": "G", "name": "Block invalid weights", "locale": "en", "description": "The container is heavier than the material and container together.",
     "turns": ["Iron 5 kilo, dabba 8 kilo, rate 20 rupees.", "Confirm."], "expected": "Clarification"},
    {"id": "H", "name": "Cancel a transaction", "locale": "en", "description": "End a draft without issuing a receipt.",
     "turns": ["Plastic 15 kilo.", "Cancel."], "expected": "Cancelled"},
]

