from .money import show_value

COPY = {
    "en": {
        "reviewed": True,
        "greeting": "Tell me the material, total weight, container weight and rate.",
        "material": "What material are you weighing?",
        "gross": "What is the total weight, in kilograms?",
        "tare": "What is the container weight? Say zero if there is no container.",
        "rate": "What is the rate in rupees per kilogram?",
        "repeat": "Please move closer and repeat. {question}",
        "digits": "Say each digit separately, for example one, five. {question}",
        "digits_repeat": "I heard {value}. Say those digits again so I can check them.",
        "conflict": "Did you say {first} or {second}? {question}",
        "invalid": "Please check that value. {question}",
        "weights": "The container weight must be less than the total weight. Please repeat both weights.",
        "readback": "{material}. Total weight {gross} kilograms. Container {tare} kilograms. Net weight {net} kilograms. Rate {rate} rupees per kilogram. Total {total} rupees. Say confirm if correct, or tell me what to change.",
        "change": "Rate changed from {old} to {new} rupees per kilogram. ",
        "correct": "What should I change? Say the field and its correct value.",
        "confirmed": "Transaction confirmed. The agreed amount is {total} rupees. Your receipt is ready.",
        "confirm_repeat": "Please say confirm once more so I can be sure.",
        "cancelled": "Transaction cancelled. No receipt was saved.",
        "silence": "I did not hear anything. Please try speaking again.",
        "quiet": "That was too quiet. Please move closer and repeat.",
        "clipped": "That was too loud. Please speak a little further from the phone.",
        "audio": "I could not understand that audio. Please try again.",
    },
    "kn": {
        "reviewed": False,
        "greeting": "ವಸ್ತು, ಒಟ್ಟು ತೂಕ, ಡಬ್ಬಾದ ತೂಕ ಮತ್ತು ದರ ಹೇಳಿ.",
        "material": "ಯಾವ ವಸ್ತುವನ್ನು ತೂಗುತ್ತಿದ್ದೀರಿ?",
        "gross": "ಒಟ್ಟು ತೂಕ ಎಷ್ಟು ಕಿಲೋ?",
        "tare": "ಡಬ್ಬಾದ ತೂಕ ಎಷ್ಟು? ಡಬ್ಬಾ ಇಲ್ಲದಿದ್ದರೆ ಸೊನ್ನೆ ಎಂದು ಹೇಳಿ.",
        "rate": "ಪ್ರತಿ ಕಿಲೋಗೆ ಎಷ್ಟು ರೂಪಾಯಿ?",
        "repeat": "ದಯವಿಟ್ಟು ಹತ್ತಿರ ಬಂದು ಮತ್ತೆ ಹೇಳಿ. {question}",
        "digits": "ಅಂಕೆಗಳನ್ನು ಒಂದೊಂದಾಗಿ ಹೇಳಿ. ಉದಾಹರಣೆಗೆ ಒಂದು, ಐದು. {question}",
        "digits_repeat": "ನಾನು {value} ಎಂದು ಕೇಳಿದೆ. ಪರಿಶೀಲಿಸಲು ಆ ಅಂಕೆಗಳನ್ನು ಮತ್ತೆ ಹೇಳಿ.",
        "conflict": "ನೀವು {first} ಅಥವಾ {second} ಎಂದಿರಾ? {question}",
        "invalid": "ದಯವಿಟ್ಟು ಆ ಸಂಖ್ಯೆಯನ್ನು ಪರಿಶೀಲಿಸಿ. {question}",
        "weights": "ಡಬ್ಬಾದ ತೂಕ ಒಟ್ಟು ತೂಕಕ್ಕಿಂತ ಕಡಿಮೆ ಇರಬೇಕು. ಎರಡೂ ತೂಕಗಳನ್ನು ಮತ್ತೆ ಹೇಳಿ.",
        "readback": "{material}. ಒಟ್ಟು ತೂಕ {gross} ಕಿಲೋ. ಡಬ್ಬಾದ ತೂಕ {tare} ಕಿಲೋ. ನಿವ್ವಳ ತೂಕ {net} ಕಿಲೋ. ಪ್ರತಿ ಕಿಲೋಗೆ {rate} ರೂಪಾಯಿ. ಒಟ್ಟು {total} ರೂಪಾಯಿ. ಸರಿಯಾಗಿದ್ದರೆ ಖಚಿತಪಡಿಸಿ ಎಂದು ಹೇಳಿ.",
        "change": "ದರ ಪ್ರತಿ ಕಿಲೋಗೆ {old} ರೂಪಾಯಿಯಿಂದ {new} ರೂಪಾಯಿಗೆ ಬದಲಾಗಿದೆ. ",
        "correct": "ಏನನ್ನು ಬದಲಿಸಬೇಕು? ವಿವರ ಮತ್ತು ಸರಿಯಾದ ಮೌಲ್ಯ ಹೇಳಿ.",
        "confirmed": "ವಹಿವಾಟು ಖಚಿತವಾಗಿದೆ. ಒಟ್ಟು {total} ರೂಪಾಯಿ. ರಸೀದಿ ಸಿದ್ಧವಾಗಿದೆ.",
        "confirm_repeat": "ದಯವಿಟ್ಟು ಖಚಿತಪಡಿಸಿ ಎಂದು ಮತ್ತೊಮ್ಮೆ ಹೇಳಿ.",
        "cancelled": "ವಹಿವಾಟು ರದ್ದಾಗಿದೆ. ರಸೀದಿ ಉಳಿಸಿಲ್ಲ.",
        "silence": "ನನಗೆ ಏನೂ ಕೇಳಿಸಲಿಲ್ಲ. ದಯವಿಟ್ಟು ಮತ್ತೆ ಹೇಳಿ.",
        "quiet": "ಧ್ವನಿ ಕೇಳಿಸಲಿಲ್ಲ. ಹತ್ತಿರ ಬಂದು ಮತ್ತೆ ಹೇಳಿ.",
        "clipped": "ಧ್ವನಿ ತುಂಬಾ ಜೋರಾಗಿದೆ. ಸ್ವಲ್ಪ ದೂರದಿಂದ ಹೇಳಿ.",
        "audio": "ಆ ಧ್ವನಿಯನ್ನು ಅರ್ಥಮಾಡಿಕೊಳ್ಳಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ. ಮತ್ತೆ ಹೇಳಿ.",
    },
    "hi": {
        "reviewed": False,
        "greeting": "सामान, कुल वज़न, डब्बे का वज़न और भाव बताइए।",
        "material": "आप कौन सा सामान तौल रहे हैं?",
        "gross": "कुल वज़न कितने किलो है?",
        "tare": "डब्बे का वज़न क्या है? डब्बा नहीं है तो शून्य कहें।",
        "rate": "प्रति किलो कितने रुपये?",
        "repeat": "कृपया पास आकर फिर बोलें। {question}",
        "digits": "अंक अलग-अलग बोलें, जैसे एक, पाँच। {question}",
        "digits_repeat": "मुझे {value} सुनाई दिया। जाँच के लिए वे अंक फिर कहें।",
        "conflict": "आपने {first} कहा या {second}? {question}",
        "invalid": "कृपया इस संख्या को जाँचें। {question}",
        "weights": "डब्बे का वज़न कुल वज़न से कम होना चाहिए। दोनों वज़न फिर बताइए।",
        "readback": "{material}। कुल वज़न {gross} किलो। डब्बा {tare} किलो। शुद्ध वज़न {net} किलो। भाव {rate} रुपये प्रति किलो। कुल {total} रुपये। सही हो तो हाँ पक्का कहें।",
        "change": "भाव {old} से बदलकर {new} रुपये प्रति किलो हो गया है। ",
        "correct": "क्या बदलना है? उस हिस्से का नाम और सही संख्या बताइए।",
        "confirmed": "लेन-देन पक्का। कुल {total} रुपये। रसीद तैयार है।",
        "confirm_repeat": "पक्का करने के लिए फिर से हाँ पक्का कहें।",
        "cancelled": "लेन-देन रद्द। रसीद नहीं बनी।",
        "silence": "कुछ सुनाई नहीं दिया। कृपया फिर बोलें।",
        "quiet": "आवाज़ धीमी थी। कृपया पास आकर बोलें।",
        "clipped": "आवाज़ बहुत तेज़ थी। थोड़ा दूर से बोलें।",
        "audio": "आवाज़ समझ नहीं आई। कृपया फिर बोलें।",
    },
}
MATERIAL_NAMES = {
    "kn": dict(zip(
        ("paper", "newspaper", "cardboard", "plastic", "iron", "aluminium", "copper", "glass", "mixed scrap"),
        ("ಕಾಗದ", "ಪತ್ರಿಕೆ", "ರಟ್ಟು", "ಪ್ಲಾಸ್ಟಿಕ್", "ಕಬ್ಬಿಣ", "ಅಲ್ಯೂಮಿನಿಯಂ", "ತಾಮ್ರ", "ಗಾಜು", "ಮಿಶ್ರ ಗುಜರಿ"),
        strict=True,
    )),
    "hi": dict(zip(
        ("paper", "newspaper", "cardboard", "plastic", "iron", "aluminium", "copper", "glass", "mixed scrap"),
        ("कागज़", "अख़बार", "गत्ता", "प्लास्टिक", "लोहा", "एल्युमिनियम", "ताँबा", "काँच", "मिला-जुला कबाड़"),
        strict=True,
    )),
}


def line(locale: str, key: str, **values) -> str:
    return COPY[locale][key].format(**values)


def readback(locale: str, values: dict, calc: dict, old_rate: int | None) -> str:
    material = MATERIAL_NAMES.get(locale, {}).get(values["material"], values["material"].capitalize())
    prompt = line(locale, "readback", material=material, gross=show_value("gross", values["gross"]),
                  tare=show_value("tare", values["tare"]), net=show_value("net", calc["net_g"]),
                  rate=show_value("rate", values["rate"]), total=show_value("total_paise", calc["total_paise"]))
    if old_rate is not None and old_rate != values["rate"]:
        return line(locale, "change", old=show_value("rate", old_rate), new=show_value("rate", values["rate"])) + prompt
    return prompt

