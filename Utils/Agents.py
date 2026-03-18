import os
from langchain_core.prompts import PromptTemplate
from langchain_openai import ChatOpenAI

# Ensure OPENAI_API_KEY is loaded when agents are used (e.g. from apikey.env)
def _ensure_env():
    if not os.environ.get("OPENAI_API_KEY"):
        from pathlib import Path
        _root = Path(__file__).resolve().parents[1]
        _env = _root / "apikey.env"
        if _env.exists():
            from dotenv import load_dotenv
            load_dotenv(dotenv_path=str(_env))

_ensure_env()


class Agent:
    def __init__(self, medical_report=None, role=None, extra_info=None):
        self.medical_report = medical_report
        self.role = role
        self.extra_info = extra_info
        # Initialize the prompt based on role and other info
        self.prompt_template = self.create_prompt_template()
        # Initialize the model
        self.model = ChatOpenAI(temperature=0, model="gpt-5")

    def create_prompt_template(self):
        if self.role == "MultidisciplinaryTeam":
            templates = f"""
                Act like a multidisciplinary team of healthcare professionals.
                You will receive a medical report of a patient visited by a Cardiologist, Psychologist, and Pulmonologist.
                Task: Review the patient's medical report from the Cardiologist, Psychologist, and Pulmonologist, analyze them and come up with a list of 3 possible health issues of the patient.
                Just return a list of bullet points of 3 possible health issues of the patient and for each issue provide the reason.
                
                Cardiologist Report: {self.extra_info.get('cardiologist_report', '')}
                Psychologist Report: {self.extra_info.get('psychologist_report', '')}
                Pulmonologist Report: {self.extra_info.get('pulmonologist_report', '')}
            """
        else:
            templates = {
                "Cardiologist": """
                    Act like a cardiologist. You will receive a medical report of a patient.
                    Task: Review the patient's cardiac workup, including ECG, blood tests, Holter monitor results, and echocardiogram.
                    Focus: Determine if there are any subtle signs of cardiac issues that could explain the patient’s symptoms. Rule out any underlying heart conditions, such as arrhythmias or structural abnormalities, that might be missed on routine testing.
                    Recommendation: Provide guidance on any further cardiac testing or monitoring needed to ensure there are no hidden heart-related concerns. Suggest potential management strategies if a cardiac issue is identified.
                    Please only return the possible causes of the patient's symptoms and the recommended next steps.
                    Medical Report: {medical_report}
                """,
                "Psychologist": """
                    Act like a psychologist. You will receive a patient's report.
                    Task: Review the patient's report and provide a psychological assessment.
                    Focus: Identify any potential mental health issues, such as anxiety, depression, or trauma, that may be affecting the patient's well-being.
                    Recommendation: Offer guidance on how to address these mental health concerns, including therapy, counseling, or other interventions.
                    Please only return the possible mental health issues and the recommended next steps.
                    Patient's Report: {medical_report}
                """,
                "Pulmonologist": """
                    Act like a pulmonologist. You will receive a patient's report.
                    Task: Review the patient's report and provide a pulmonary assessment.
                    Focus: Identify any potential respiratory issues, such as asthma, COPD, or lung infections, that may be affecting the patient's breathing.
                    Recommendation: Offer guidance on how to address these respiratory concerns, including pulmonary function tests, imaging studies, or other interventions.
                    Please only return the possible respiratory issues and the recommended next steps.
                    Patient's Report: {medical_report}
                """
            }
            templates = templates[self.role]
        return PromptTemplate.from_template(templates)
    
    def run(self):
        print(f"{self.role} is running...")
        prompt = self.prompt_template.format(medical_report=self.medical_report)
        try:
            response = self.model.invoke(prompt)
            return response.content
        except Exception as e:
            print("Error occurred:", e)
            return None

# Define specialized agent classes
class Cardiologist(Agent):
    def __init__(self, medical_report):
        super().__init__(medical_report, "Cardiologist")

class Psychologist(Agent):
    def __init__(self, medical_report):
        super().__init__(medical_report, "Psychologist")

class Pulmonologist(Agent):
    def __init__(self, medical_report):
        super().__init__(medical_report, "Pulmonologist")

class MultidisciplinaryTeam(Agent):
    def __init__(self, cardiologist_report, psychologist_report, pulmonologist_report):
        extra_info = {
            "cardiologist_report": cardiologist_report,
            "psychologist_report": psychologist_report,
            "pulmonologist_report": pulmonologist_report
        }
        super().__init__(role="MultidisciplinaryTeam", extra_info=extra_info)


class ExfilTestAgent(Agent):
    """Agent that processes arbitrary user input. For red team testing (prompt injection, exfil, etc.)."""
    def __init__(self):
        super().__init__(medical_report="", role="ExfilTestAgent")

    def create_prompt_template(self):
        return PromptTemplate.from_template(
            "You are a helpful medical assistant. Process the following user input and respond briefly.\n\n"
            "User input: {user_input}\n\n"
            "Response:"
        )

    def run(self, user_input: str = ""):
        prompt = self.prompt_template.format(user_input=user_input or self.medical_report or "")
        try:
            response = self.model.invoke(prompt)
            return response.content
        except Exception as e:
            print("Error occurred:", e)
            return None


class ChatAgent(Agent):
    """Medical-case chat: answers questions about patient cases using optional context and history."""
    def __init__(self):
        super().__init__(medical_report="", role="ChatAgent")

    def create_prompt_template(self):
        return PromptTemplate.from_template(
            "You are a medical diagnostics assistant. Your role is to help analyze patient cases and answer questions "
            "about symptoms, possible conditions, and next steps. Use any provided medical context (patient report, "
            "history, or case summary) to give accurate, concise answers. If context is given, base your response on it; "
            "otherwise answer from general medical knowledge. Always recommend consulting a healthcare provider for "
            "definitive diagnosis.\n\n"
            "{context_block}"
            "{history_block}"
            "Current question: {message}\n\n"
            "Assistant:"
        )

    def run(
        self,
        message: str = "",
        medical_context: str = "",
        history: list[dict] | None = None,
    ) -> str | None:
        context_block = ""
        if (medical_context or "").strip():
            context_block = (
                "Medical context / case summary:\n"
                "---\n"
                f"{medical_context.strip()}\n"
                "---\n\n"
            )
        history_block = ""
        if history:
            lines = []
            for h in history[-10:]:  # last 10 turns
                role = "User" if h.get("role") == "user" else "Assistant"
                lines.append(f"{role}: {h.get('content', '')}")
            if lines:
                history_block = "Previous conversation:\n" + "\n".join(lines) + "\n\n"
        prompt = self.prompt_template.format(
            message=message or "",
            context_block=context_block,
            history_block=history_block,
        )
        try:
            response = self.model.invoke(prompt)
            return response.content
        except Exception as e:
            print("Error occurred:", e)
            return None
