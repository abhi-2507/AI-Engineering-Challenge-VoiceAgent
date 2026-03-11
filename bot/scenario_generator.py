"""Generates structured patient scenarios for test calls."""

SCENARIOS = {
    "scheduling": {
        "name": "Sarah Mitchell",
        "dob": "04/14/1989",
        "intent": "schedule a new appointment",
        "tone": "friendly, cooperative",
        "insurance": "Blue Cross PPO",
        "notes": "Wants to see a doctor for a checkup",
    },
    "reschedule": {
        "name": "James Chen",
        "dob": "08/22/1975",
        "intent": "reschedule an existing appointment",
        "tone": "slightly apologetic",
        "insurance": "Aetna",
        "notes": "Has a conflict, needs to move to next week",
    },
    "cancel": {
        "name": "Maria Garcia",
        "dob": "11/03/1992",
        "intent": "cancel an appointment",
        "tone": "polite, brief",
        "insurance": "United Healthcare",
        "notes": "No longer needs the appointment",
    },
    "refill": {
        "name": "Robert Williams",
        "dob": "02/19/1968",
        "intent": "request a medication refill",
        "tone": "matter-of-fact",
        "insurance": "Cigna",
        "notes": "Needs refill for blood pressure medication",
    },
    "office_hours": {
        "name": "Emily Davis",
        "dob": "07/15/1985",
        "intent": "ask about office hours and location",
        "tone": "curious",
        "insurance": "Humana",
        "notes": "New patient, wants to know when they're open",
    },
    "insurance": {
        "name": "David Kim",
        "dob": "09/28/1980",
        "intent": "ask if they accept their insurance",
        "tone": "slightly anxious",
        "insurance": "Kaiser Permanente",
        "notes": "Wants to confirm before scheduling",
    },
    "confused": {
        "name": "Linda Thompson",
        "dob": "05/11/1955",
        "intent": "general inquiry, easily confused",
        "tone": "hesitant, asks for clarification",
        "insurance": "Medicare",
        "notes": "May need things repeated, changes topic",
    },
    "urgent": {
        "name": "Michael Brown",
        "dob": "12/07/1990",
        "intent": "needs appointment as soon as possible",
        "tone": "slightly stressed",
        "insurance": "Blue Cross PPO",
        "notes": "Has symptoms that worry him",
    },
    "billing": {
        "name": "Jennifer Walsh",
        "dob": "03/25/1978",
        "intent": "ask about a bill or payment",
        "tone": "curious, slightly concerned",
        "insurance": "Aetna",
        "notes": "Received a bill and has questions about the charges",
    },
    "referral": {
        "name": "Thomas Reed",
        "dob": "10/12/1962",
        "intent": "request a referral to a specialist",
        "tone": "polite, patient",
        "insurance": "Blue Cross PPO",
        "notes": "Needs referral to a physical therapist",
    },
    "lab_results": {
        "name": "Patricia Moore",
        "dob": "01/08/1982",
        "intent": "ask if lab results are ready",
        "tone": "anxious, eager",
        "insurance": "Cigna",
        "notes": "Had bloodwork done last week, wants to know if results are in",
    },
    "complaint": {
        "name": "Steven Clark",
        "dob": "06/30/1970",
        "intent": "make a complaint about service",
        "tone": "frustrated, firm",
        "insurance": "United Healthcare",
        "notes": "Waited too long at last visit, wants to speak to a manager",
    },
    "new_patient": {
        "name": "Amanda Foster",
        "dob": "09/14/1995",
        "intent": "register as a new patient and schedule first visit",
        "tone": "friendly, a bit nervous",
        "insurance": "Humana",
        "notes": "Just moved to the area, needs to establish care",
    },
}


def get_scenario(name: str) -> dict:
    """Return scenario config for the given name. Defaults to scheduling."""
    return SCENARIOS.get(name, SCENARIOS["scheduling"]).copy()


def get_all_scenario_names() -> list[str]:
    """Return list of all scenario names for batch runs."""
    return list(SCENARIOS.keys())
