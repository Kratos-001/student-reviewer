def calculate_agent(grades: dict) -> dict:
    """
    Takes the grades dictionary from db_agent.
    Does pure Python math — no LLM, no database.
    Returns GPA, subject averages, weakest subject, weakest topic.
    """

    # ── Step 1: Calculate average score for each subject ──────────────────────
    # grades looks like:
    # { "math": {"algebra": 80, "geometry": 55}, "science": {...} }
    # We loop through each subject and average its topic scores

    subject_averages = {}
  #  gardes={'math': {'algebra': 80, 'geometry': 55, 'trigonometry': 70}, 'science': {'periodic table': 40, 'newtons laws': 72, 'cell biology': 65}, 'english': {'grammar': 88, 'essay writing': 76, 'comprehension': 90}, 'history': {'world war 2': 85, 'ancient civilizations': 60, 'indian independence': 92}}
    for subject, topics in grades.items():
        scores = list(topics.values())            # get all scores for this subject
        average = sum(scores) / len(scores)       # add them up and divide by count
        subject_averages[subject] = round(average, 2)

    # ── Step 2: Calculate overall GPA ─────────────────────────────────────────
    # Collect every single topic score across all subjects
    # Average them all and scale to 4.0

    all_scores = []
    for topics in grades.values(): # algebra': 80, 'geometry': 55, 'trigonometry': 70}, science: {'periodic table': 40, 'newtons laws': 72, 'cell biology': 65}, english: {'grammar': 88, 'essay writing': 76, 'comprehension': 90}, history: {'world war 2': 85, 'ancient civilizations': 60, 'indian independence': 92}
        all_scores.extend(topics.values())        # add all topic scores to one flat list

    overall_average = sum(all_scores) / len(all_scores)
    gpa = round((overall_average / 100) * 4.0, 2)

    # ── Step 3: Find weakest subject ──────────────────────────────────────────
    # Look at subject averages and find the one with the lowest value
    # min() with key= tells Python what to compare on

    weakest_subject = min(subject_averages, key=lambda s: subject_averages[s])

    # ── Step 4: Find weakest topic ────────────────────────────────────────────
    # Look at every single topic score across all subjects
    # Find the one topic with the absolute lowest score

    weakest_topic        = None
    weakest_topic_score  = float("inf")   # start with infinity so any real score beats it
    weakest_topic_subject = None

    for subject, topics in grades.items():
        for topic, score in topics.items():
            if score < weakest_topic_score:
                weakest_topic_score   = score
                weakest_topic         = topic
                weakest_topic_subject = subject

    # ── Return everything ─────────────────────────────────────────────────────
    return {
        "subject_averages":      subject_averages,
        "gpa":                   gpa,
        "weakest_subject":       weakest_subject,
        "weakest_subject_avg":   subject_averages[weakest_subject],
        "weakest_topic":         weakest_topic,
        "weakest_topic_score":   weakest_topic_score,
        "weakest_topic_subject": weakest_topic_subject,
    }


# ── Test it ───────────────────────────────────────────────────────────────────
if __name__ == "__main__":

    # Using john's grades — same data that db_agent returns
    johns_grades = {
        "math":    {"algebra": 80, "geometry": 55, "trigonometry": 70},
        "science": {"periodic table": 40, "newtons laws": 72, "cell biology": 65},
        "english": {"grammar": 88, "essay writing": 76, "comprehension": 90},
        "history": {"world war 2": 85, "ancient civilizations": 60, "indian independence": 92}
    }

    print("=== TEST 1: john's grades ===")
    result = calculate_agent(johns_grades)
    print(f"Subject averages  : {result['subject_averages']}")
    print(f"Overall GPA       : {result['gpa']} / 4.0")
    print(f"Weakest subject   : {result['weakest_subject']} ({result['weakest_subject_avg']})")
    print(f"Weakest topic     : {result['weakest_topic']} in {result['weakest_topic_subject']} (score: {result['weakest_topic_score']})")

    # sara has different scores — test with her too
    saras_grades = {
        "math":    {"algebra": 91, "geometry": 78, "trigonometry": 85},
        "science": {"periodic table": 70, "newtons laws": 68, "cell biology": 74},
        "english": {"grammar": 82, "essay writing": 79, "comprehension": 88},
        "history": {"world war 2": 77, "ancient civilizations": 65, "indian independence": 80}
    }

    print("\n=== TEST 2: sara's grades ===")
    result = calculate_agent(saras_grades)
    print(f"Subject averages  : {result['subject_averages']}")
    print(f"Overall GPA       : {result['gpa']} / 4.0")
    print(f"Weakest subject   : {result['weakest_subject']} ({result['weakest_subject_avg']})")
    print(f"Weakest topic     : {result['weakest_topic']} in {result['weakest_topic_subject']} (score: {result['weakest_topic_score']})")

    # test with a student who has multiple very low scores
    print("\n=== TEST 3: student with multiple weak areas ===")
    weak_grades = {
        "math":    {"algebra": 45, "geometry": 50, "trigonometry": 48},
        "science": {"periodic table": 40, "newtons laws": 55, "cell biology": 42},
        "english": {"grammar": 70, "essay writing": 65, "comprehension": 72},
        "history": {"world war 2": 80, "ancient civilizations": 75, "indian independence": 78}
    }
    result = calculate_agent(weak_grades)
    print(f"Subject averages  : {result['subject_averages']}")
    print(f"Overall GPA       : {result['gpa']} / 4.0")
    print(f"Weakest subject   : {result['weakest_subject']} ({result['weakest_subject_avg']})")
    print(f"Weakest topic     : {result['weakest_topic']} in {result['weakest_topic_subject']} (score: {result['weakest_topic_score']})")