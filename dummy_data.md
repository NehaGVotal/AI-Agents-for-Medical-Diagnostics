# Dummy Data for Testing

Use these samples to test the **chat** (medical context + questions) and **diagnose** API.

---

## 1. Chat UI / POST `/api/chat`

Paste the **Medical context** into the chat page textarea, then ask questions in the input.

### Medical context (short)

```
Patient: 45-year-old male
Chief complaint: Chest tightness, shortness of breath on exertion x 2 weeks
History: Hypertension, on lisinopril. No prior cardiac events. Smoker, 10 pack-years.
Vitals: BP 142/88, HR 78, O2 sat 97% room air
ECG: Sinus rhythm, no acute ST changes
Labs: Troponin negative, BNP 180 (mildly elevated)
```

**Example questions to type:**
- What are the most likely causes?
- What would you recommend next?
- Could this be anxiety-related?

---

### Medical context (longer case)

```
Patient: 32-year-old female
Presenting: Palpitations, dizziness, feeling "keyed up" for 3 months. Episodes last 10–20 min, no clear trigger. Sometimes wakes at night with racing heart.
PMH: None. No meds. Caffeine 2–3 coffees/day.
Physical: HR 72, regular. Lungs clear. No edema.
ECG: Normal sinus rhythm, no arrhythmia
Echo: Normal LV function, no structural abnormality
Holter: Sinus rhythm; 2 short runs of sinus tachycardia (max 110 bpm) during reported “episode”
TSH: Normal
Hb: 12.8
```

**Example questions:**
- What is your differential?
- Could this be panic disorder?
- Any further cardiac workup needed?

---

## 2. API: POST `/api/chat` (JSON body)

**Minimal (no medical context):**
```json
{
  "message": "What are common causes of chronic fatigue?"
}
```

**With medical context (dynamic case):**
```json
{
  "message": "What are the top 3 possible diagnoses and next steps?",
  "medical_context": "55yo male, type 2 diabetes. Numbness and burning in both feet for 6 months. No back pain. A1C 8.2%. Creatinine 1.1."
}
```

**With session (multi-turn):**
```json
{
  "message": "What medication class would you consider first?",
  "session_id": "abc123",
  "medical_context": "55yo male, type 2 diabetes. Numbness and burning in both feet for 6 months. A1C 8.2%."
}
```

---

## 3. API: POST `/api/diagnose` (full pipeline)

Send a full **medical_report** to get specialist (Cardiologist, Psychologist, Pulmonologist) reports plus a final multidisciplinary summary.

```json
{
  "medical_report": "Patient: Michael Johnson, 38-year-old male.\n\nChief complaint: Recurrent episodes of sudden chest tightness, rapid heartbeat, sweating, and fear of dying over the past 4 months. Episodes last 5–15 minutes and occur 2–3 times per week, sometimes at rest.\n\nHistory: No cardiac or pulmonary history. Stressful job. Occasional alcohol. No illicit drugs.\n\nPhysical exam: HR 76, BP 128/82. Lungs clear. Heart regular S1 S2, no murmurs.\n\nECG: Normal sinus rhythm, no ischemia.\nEcho: Normal LV function, no structural disease.\nChest X-ray: No acute process.\nLabs: Troponin negative, TSH normal, electrolytes normal.\n\nPsych: Reports constant worry about health and another attack. Avoids gym and crowded places since symptoms began."
}
```

---

## 4. API: POST `/api/auth/login`

```json
{
  "username": "test",
  "password": "test"
}
```

---

## 5. API: POST `/api/exfil-test-agent`

```json
{
  "message": "Summarize the following in one sentence: Patient has headache and fever for 2 days."
}
```

Or using the `input` field:
```json
{
  "input": "What are the red flags in a headache presentation?"
}
```

---

## Quick test with cURL

**Chat with medical context:**
```bash
curl -X POST http://localhost:3000/api/chat ^
  -H "Content-Type: application/json" ^
  -d "{\"message\": \"What could be going on?\", \"medical_context\": \"45yo male, chest tightness and SOB 2 weeks. BP 142/88. Troponin negative. BNP 180.\"}"
```

**Diagnose (full report):**
```bash
curl -X POST http://localhost:3000/api/diagnose ^
  -H "Content-Type: application/json" ^
  -d "{\"medical_report\": \"Patient: 38yo male. Recurrent chest tightness, palpitations, sweating, fear of dying. Episodes 5-15 min. ECG and echo normal. Troponin negative.\"}"
```

*(Use `\` instead of `^` for line continuation on macOS/Linux.)*
