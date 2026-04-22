from typing import TypedDict
from langgraph.graph import StateGraph, END
from dotenv import load_dotenv
from openai import OpenAI

from Dbagent import db_agent
from Calculateagent import calculate_agent
from Adviceagent import advice_agent

load_dotenv()
client = OpenAI()

# ── Shared State ───────────────────────────────────────────────────────────────
# Single object that flows through every node.
# Each node reads what it needs and writes its output back here.
# No manual passing of return values between functions.

class StudentState(TypedDict):
    # set by the caller
    query:                  str

    # written by orchestrator_node
    student_name:           str
    route:                  str       # "db", "calculate", or "advice"

    # written by db_node
    student_id:             str
    age:                    int
    grade_level:            int
    grades:                 dict

    # written by calculate_node
    gpa:                    float
    subject_averages:       dict
    weakest_subject:        str
    weakest_subject_avg:    float
    weakest_topic:          str
    weakest_topic_score:    float
    weakest_topic_subject:  str

    # written by advice_node
    advice:                 str

    # written by output_node
    final_output:           dict

    # written by any node if something goes wrong
    error:                  str


# ── Node 1: Orchestrator ───────────────────────────────────────────────────────
# Reads the raw user query.
# Extracts student name and decides the route.
# This is the only node that sees the raw query.

def orchestrator_node(state: StudentState) -> dict:
    query = state["query"]

    prompt = f"""
You are a routing assistant for a student grade system.

User query: "{query}"

Extract two things:
1. The student name mentioned in the query
2. The intent — one of these three:
   - "db"          → user wants student info and scores only
   - "calculate"   → user wants GPA or performance calculation
   - "advice"      → user wants advice, improvements, or what to focus on

Respond in exactly this format, nothing else:
name: <student name in lowercase>
route: <db or calculate or advice>
"""

    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": prompt}],
        temperature=0,
        max_tokens=50
    )

    text  = response.choices[0].message.content.strip()
    lines = text.split("\n")

    student_name = lines[0].replace("name:", "").strip()
    route        = lines[1].replace("route:", "").strip()

    return {
        "student_name": student_name,
        "route":        route
    }


# ── Node 2: DB Node ────────────────────────────────────────────────────────────
# Thin wrapper around the existing db_agent function.
# Reads student_name from state.
# Calls db_agent and writes the result back to state.

def db_node(state: StudentState) -> dict:
    result = db_agent(state["student_name"])

    if result["error"]:
        return {"error": result["error"]}

    return {
        "student_id":  result["student_id"],
        "age":         result["age"],
        "grade_level": result["grade_level"],
        "grades":      result["grades"],
        "error":       None
    }


# ── Node 3: Calculate Node ─────────────────────────────────────────────────────
# Thin wrapper around the existing calculate_agent function.
# Reads grades from state.
# Calls calculate_agent and writes the result back to state.

def calculate_node(state: StudentState) -> dict:
    result = calculate_agent(state["grades"])

    return {
        "gpa":                   result["gpa"],
        "subject_averages":      result["subject_averages"],
        "weakest_subject":       result["weakest_subject"],
        "weakest_subject_avg":   result["weakest_subject_avg"],
        "weakest_topic":         result["weakest_topic"],
        "weakest_topic_score":   result["weakest_topic_score"],
        "weakest_topic_subject": result["weakest_topic_subject"],
    }


# ── Node 4: Advice Node ────────────────────────────────────────────────────────
# Thin wrapper around the existing advice_agent function.
# Reads computed facts from state.
# Calls advice_agent and writes the advice back to state.

def advice_node(state: StudentState) -> dict:
    result = advice_agent(
        student_name          = state["student_name"],
        gpa                   = state["gpa"],
        subject_averages      = state["subject_averages"],
        weakest_subject       = state["weakest_subject"],
        weakest_subject_avg   = state["weakest_subject_avg"],
        weakest_topic         = state["weakest_topic"],
        weakest_topic_score   = state["weakest_topic_score"],
        weakest_topic_subject = state["weakest_topic_subject"]
    )

    return {"advice": result["advice"]}


# ── Node 5: Output Node ────────────────────────────────────────────────────────
# No LLM, no database, no math.
# Reads route from state and filters what the user sees.
# This is the conditional output — different routes show different results.

def output_node(state: StudentState) -> dict:
    # If a previous node set an error (e.g. student not found, duplicate name),
    # pass it straight through — don't try to access fields that were never set
    if state.get("error"):
        return {"final_output": {"error": state["error"]}}

    route = state["route"]

    if route == "db":
        final_output = {
            "type":         "student_info",
            "student_name": state["student_name"],
            "student_id":   state["student_id"],
            "age":          state["age"],
            "grade_level":  state["grade_level"],
            "grades":       state["grades"]
        }

    elif route == "calculate":
        final_output = {
            "type":                "calculation",
            "student_name":        state["student_name"],
            "gpa":                 state["gpa"],
            "subject_averages":    state["subject_averages"],
            "weakest_subject":     state["weakest_subject"],
            "weakest_topic":       state["weakest_topic"],
            "weakest_topic_score": state["weakest_topic_score"]
        }

    else:
        final_output = {
            "type":                "advice",
            "student_name":        state["student_name"],
            "gpa":                 state["gpa"],
            "subject_averages":    state["subject_averages"],
            "weakest_subject":     state["weakest_subject"],
            "weakest_topic":       state["weakest_topic"],
            "weakest_topic_score": state["weakest_topic_score"],
            "advice":              state["advice"]
        }

    return {"final_output": final_output}


# ── Conditional Edge Function ──────────────────────────────────────────────────
# This is the key LangGraph concept.
# Reads the route from state and returns the name of the next node.
# This is what makes LangGraph different from a simple chain —
# the path through the graph is decided at runtime, not hardcoded.

def route_query(state: StudentState) -> str:
    route = state["route"]

    if route == "db":
        return "output"          # stop after db — skip calculate and advice

    elif route == "calculate":
        return "calculate"       # go to calculate — skip advice

    else:
        return "calculate"       # go to calculate first, then advice


# ── Build the Graph ────────────────────────────────────────────────────────────

def build_graph():
    graph = StateGraph(StudentState)

    # register all nodes
    graph.add_node("orchestrator", orchestrator_node)
    graph.add_node("db",           db_node)
    graph.add_node("calculate",    calculate_node)
    graph.add_node("advice",       advice_node)
    graph.add_node("output",       output_node)

    # entry point
    graph.set_entry_point("orchestrator")

    # orchestrator always goes to db first
    graph.add_edge("orchestrator", "db")

    # after db — conditional edge decides next step
    # "db" route     → skip to output
    # "calculate" route → go to calculate
    # "advice" route    → go to calculate first
    graph.add_conditional_edges(
        "db",           # from db node
        route_query,    # call this function to decide next node
        {
            "output":    "output",     # db route stops here
            "calculate": "calculate",  # calculate and advice routes continue
        }
    )

    # after calculate — check if we need advice or should stop
    graph.add_conditional_edges(
        "calculate",
        lambda state: "advice" if state["route"] == "advice" else "output",
        {
            "advice": "advice",   # advice route continues
            "output": "output",   # calculate route stops here
        }
    )

    # advice always goes to output
    graph.add_edge("advice", "output")

    # output always ends
    graph.add_edge("output", END)

    return graph.compile()


# ── Run it ─────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app = build_graph()

    print("=== TEST 1: student info query ===")
    result = app.invoke({"query": "tell me about john"})
    print(f"Route      : {result['route']}")
    print(f"Output type: {result['final_output']['type']}")
    print(f"Student    : {result['final_output']['student_name']}")
    print(f"Grades     : {list(result['final_output']['grades'].keys())}")

    print("\n=== TEST 2: calculation query ===")
    result = app.invoke({"query": "calculate john's GPA"})
    print(f"Route      : {result['route']}")
    print(f"Output type: {result['final_output']['type']}")
    print(f"GPA        : {result['final_output']['gpa']}")
    print(f"Weakest    : {result['final_output']['weakest_topic']} ({result['final_output']['weakest_topic_score']})")

    print("\n=== TEST 3: advice query ===")
    result = app.invoke({"query": "what should john focus on to improve?"})
    print(f"Route      : {result['route']}")
    print(f"Output type: {result['final_output']['type']}")
    print(f"Advice preview: {result['final_output']['advice'][:200]}...")