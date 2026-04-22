from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv
from Dbagent import db_agent
from Calculateagent import calculate_agent
from Adviceagent import advice_agent
from Graph import build_graph

load_dotenv()

app = FastAPI()

# ── CORS ───────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["POST"],
    allow_headers=["Content-Type"],
)

# ── Build graph once at startup ────────────────────────────────────────────────
graph = build_graph()

# ── Request models ─────────────────────────────────────────────────────────────

class QueryRequest(BaseModel):
    query: str          # natural language query — used by /query endpoint

class SearchRequest(BaseModel):
    query: str          # student name or ID — used by /search endpoint

class AnalyzeRequest(BaseModel):
    grades: dict        # grades dict from db_agent

class AdviceRequest(BaseModel):
    student_name:          str
    gpa:                   float
    subject_averages:      dict
    weakest_subject:       str
    weakest_subject_avg:   float
    weakest_topic:         str
    weakest_topic_score:   float
    weakest_topic_subject: str

# ── Endpoint 1: Full LangGraph pipeline ───────────────────────────────────────
# One natural language query in — graph decides everything — one result out
# This is the main endpoint the React frontend uses

@app.post("/query")
def query(req: QueryRequest):
    result = graph.invoke({"query": req.query})
    if result.get("error"):
        return {"error": result["error"]}
    return result["final_output"]

# ── Endpoint 2: db_agent only ─────────────────────────────────────────────────
# Useful for testing db_agent in isolation
# Also used if you want to call agents individually from the frontend

@app.post("/search")
def search(req: SearchRequest):
    return db_agent(req.query)

# ── Endpoint 3: calculate_agent only ─────────────────────────────────────────
# Useful for testing calculate_agent in isolation

@app.post("/analyze")
def analyze(req: AnalyzeRequest):
    return calculate_agent(req.grades)

# ── Endpoint 4: advice_agent only ────────────────────────────────────────────
# Useful for testing advice_agent in isolation

@app.post("/advice")
def advice(req: AdviceRequest):
    return advice_agent(
        student_name          = req.student_name,
        gpa                   = req.gpa,
        subject_averages      = req.subject_averages,
        weakest_subject       = req.weakest_subject,
        weakest_subject_avg   = req.weakest_subject_avg,
        weakest_topic         = req.weakest_topic,
        weakest_topic_score   = req.weakest_topic_score,
        weakest_topic_subject = req.weakest_topic_subject
    )