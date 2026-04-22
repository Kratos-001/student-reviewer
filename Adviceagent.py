from openai import OpenAI
from dotenv import load_dotenv
load_dotenv()
from openai import OpenAI

client = OpenAI()  # reads OPENAI_API_KEY from environment variable automatically

def advice_agent(
    student_name: str,
    gpa: float,
    subject_averages: dict,
    weakest_subject: str,
    weakest_subject_avg: float,
    weakest_topic: str,               # Algbrea =70
                                    #Trignometry =60
                                    #Geography=40
                                    #Economics =80
    weakest_topic_score: float,
    weakest_topic_subject: str
) -> dict:
    """
    Takes verified computed facts from calculate_agent.
    Makes one OpenAI API call.
    Returns structured precise advice for the student.
    No math, no database — pure LLM reasoning over verified facts.
    """

    # ── Build subject breakdown string ────────────────────────────────────────
    # Sort subjects from strongest to weakest so the prompt is clear
    sorted_subjects = sorted(subject_averages.items(), key=lambda x: x[1], reverse=True)
    #Sorted Subjects = Math ,Social
    subject_breakdown = "\n".join([
        f"- {subject}: {avg} / 100"
        for subject, avg in sorted_subjects
    ])

    # ── Build the prompt ──────────────────────────────────────────────────────
    # We pass all verified facts — the LLM never guesses any numbers
    # Its only job is to reason over these facts and write structured advice

    prompt = f"""
You are a precise and helpful academic advisor. A student named {student_name} needs specific study advice.

Here are their verified academic results — do not make up any other numbers:

OVERALL GPA: {gpa} / 4.0

SUBJECT AVERAGES (sorted strongest to weakest):
{subject_breakdown}

MOST CRITICAL WEAK AREA:
- Subject: {weakest_topic_subject}
- Topic: {weakest_topic}
- Score: {weakest_topic_score} / 100
- This is the single lowest scoring topic across all subjects

Give advice in EXACTLY this structure and order:

1. OVERALL PERFORMANCE
One sentence summary of {student_name}'s GPA and general standing. Be honest but encouraging.

2. SUBJECT BREAKDOWN
For each subject one line — say if it is strong, average, or needs work based on the score.
Strong = above 80, Average = 60 to 80, Needs work = below 60.

3. DEEP DIVE: {weakest_topic.upper()} IN {weakest_topic_subject.upper()}
This is the most important section.
- Explain why this topic matters in {weakest_topic_subject}
- List 5 specific core sub-parts of {weakest_topic} that {student_name} must focus on
- For each sub-part give one concrete thing to study or practice
Be very specific — not generic advice like "study harder"

4. STUDY PRIORITY ORDER
Number the topics {student_name} should tackle in order from most urgent to least urgent.
Base this on the subject averages — lowest score = highest priority.
List at least 4 priorities.

5. PRACTICAL STUDY TIP
One very specific actionable tip for {weakest_topic} in {weakest_topic_subject}.
Something concrete like a study method, a resource type, or a specific practice technique.

Keep the tone direct, supportive, and precise.
Address {student_name} by name throughout.
"""

    # ── Make the OpenAI API call ───────────────────────────────────────────────
    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {
                "role": "system",
                "content": "You are a precise academic advisor who gives structured, specific study advice based only on verified student data."
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0.7,   # some creativity but not too random
        max_tokens=1000    # enough for detailed structured advice
    )

    # ── Extract the response text ──────────────────────────────────────────────
    advice_text = response.choices[0].message.content

    return {
        "student_name": student_name,
        "advice":       advice_text,
        "error":        None
    }


# ── Test it ───────────────────────────────────────────────────────────────────
if __name__ == "__main__":

    print("=== TEST: advice for john ===\n")

    result = advice_agent(
        student_name         = "john",
        gpa                  = 2.91,
        subject_averages     = {
            "math":    68.33,
            "science": 59.0,
            "english": 84.67,
            "history": 79.0
        },
        weakest_subject      = "science",
        weakest_subject_avg  = 59.0,
        weakest_topic        = "periodic table",
        weakest_topic_score  = 40,
        weakest_topic_subject= "science"
    )

    if result["error"]:
        print(f"Error: {result['error']}")
    else:
        print(result["advice"])