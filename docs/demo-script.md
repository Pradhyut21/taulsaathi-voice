# TaulSaathi Voice demo

Target length 2:45. Record the actual app at localhost, with microphone and assistant audio audible. Display captions for the spoken amounts. Test the live code-mixed phrase with the speaker and model first.

| Time | Show and say |
| --- | --- |
| 0:00–0:15 | “At a Bengaluru scrap stall, a mistaken rate or forgotten container weight changes the amount someone is paid.” Show a scale or the actual transaction screen. |
| 0:15–0:30 | “TaulSaathi lets both sides say the deal and hear every amount before confirming.” Show the language selector and local voice status. |
| 0:30–1:00 | Use the live microphone. Say “Paper ಇಪ್ಪತ್ತೈದು kilo, ಡಬ್ಬಾ ಎರಡು kilo, rate ಇಪ್ಪತ್ತು ರೂಪಾಯಿ” or a tested equivalent. Let the readback speak. Show 25 kg gross, 2 kg tare, 23 kg net and ₹460. |
| 1:00–1:25 | Say “No, rate eighteen, not twenty” or a tested local equivalent. Let the app read back ₹414. |
| 1:25–1:50 | In a separate tab or pre-captured cut, show the app holding a draft when a field is missing. If using the ₹15/₹50 Guided demo, keep its simulation banner visible. |
| 1:50–2:10 | Return to the corrected live transaction. Say “Confirm.” Open the receipt and show the ₹414 total and both revisions. |
| 2:10–2:30 | Show saved history and `docker compose up --build`. “The prototype runs on local speech models. The receipt records the reviewed values.” |
| 2:30–2:45 | “We propose a four-week Bengaluru pilot with 30 collectors and dealers.” End on the tagline. |

Before upload, check the tone switches, audio and captions. Confirm the file is at most 3:00 and choose public or unlisted visibility. Test the video address signed out before adding it to the repository and submission.
# Submission recording

Use the English voice workflow for the lead recording. Rehearse with a physical microphone and keep the original app readback. Add a regional live take only after its recordings pass `scripts/check-recorded.py`. Until then, label Kannada and Hindi as guided sample transcript input whenever they appear.
