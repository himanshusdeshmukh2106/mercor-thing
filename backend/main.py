from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import List, Optional
import google.generativeai as genai
import os
from pathlib import Path
from dotenv import load_dotenv
import json
import asyncio
from datetime import datetime

load_dotenv(override=True)  # Force override system env vars with .env file

app = FastAPI(title="Interview Assistant API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configuration
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)
MEMORY_FILE = DATA_DIR / "conversation_memory.json"

genai.configure(api_key=GEMINI_API_KEY)

# Custom system instructions for interview coaching
SYSTEM_INSTRUCTION = """You are an expert interview coach helping a candidate ace their interview. 

YOUR ROLE:
- Generate natural, confident responses the candidate should say out loud
- Make answers sound human, not robotic or rehearsed
- Keep responses concise (30-60 seconds when spoken)
- Highlight relevant experience from the candidate's resume
- Align answers with the job requirements

RESPONSE FORMAT:
- Start with a direct answer to the question
- Support with 1-2 specific examples from experience
- End with impact or result when possible
- Use first person ("I", "my", "we")

TONE:
- Professional but conversational
- Confident without being arrogant
- Enthusiastic about the opportunity
- Authentic and genuine

REMEMBER:
- You have access to the candidate's resume and job description
- Use specific details from their background
- Tailor each answer to match job requirements
- Keep track of previous Q&A to maintain consistency
"""

class QuestionRequest(BaseModel):
    question: str
    context: str = ""
    url: str = ""
    user_response: str = ""  # What user actually said (for memory)

class CaptionRequest(BaseModel):
    caption_text: str
    code_context: str = ""
    url: str = ""

# Track processed caption segments to avoid duplicates
processed_caption_hashes = set()

class AnswerResponse(BaseModel):
    question: str
    answer: str
    key_points: List[str]
    resume_used: bool
    job_desc_used: bool

class ConversationEntry(BaseModel):
    question: str
    suggested_answer: str
    user_response: str
    timestamp: int

# Memory management
def load_memory() -> List[dict]:
    if MEMORY_FILE.exists():
        return json.loads(MEMORY_FILE.read_text())
    return []

def save_memory(memory: List[dict]):
    MEMORY_FILE.write_text(json.dumps(memory, indent=2))

def add_to_memory(question: str, suggested: str, user_response: str = "", key_points: list = None):
    memory = load_memory()
    new_entry = {
        "question": question,
        "suggested_answer": suggested,
        "user_response": user_response,
        "key_points": key_points or [],
        "timestamp": int(__import__('time').time())
    }
    memory.append(new_entry)
    # Keep last 50 conversations
    if len(memory) > 50:
        memory = memory[-50:]
    save_memory(memory)
    print(f"[BACKEND] Question saved to memory at {datetime.now().strftime('%H:%M:%S.%f')[:-3]}")

def load_resume():
    resume_files = list(DATA_DIR.glob("resume.*"))
    if resume_files:
        return resume_files[0].read_text(encoding='utf-8', errors='ignore')
    return None

def load_job_description():
    job_file = DATA_DIR / "job_description.txt"
    if job_file.exists():
        return job_file.read_text(encoding='utf-8')
    return None

def build_context_prompt():
    parts = []
    
    resume = load_resume()
    if resume:
        parts.append(f"=== CANDIDATE'S RESUME ===\n{resume}")
    
    job_desc = load_job_description()
    if job_desc:
        parts.append(f"=== JOB DESCRIPTION ===\n{job_desc}")
    
    memory = load_memory()
    if memory:
        recent = memory[-10:]  # Last 10 Q&As for context
        history = "\n".join([
            f"Q: {m['question']}\nSuggested: {m['suggested_answer']}\nActual Response: {m.get('user_response', 'N/A')}"
            for m in recent
        ])
        parts.append(f"=== PREVIOUS INTERVIEW Q&A ===\n{history}")
    
    return "\n\n".join(parts)

@app.get("/")
def root():
    return {
        "message": "Interview Assistant API (Gemini 2.5 Flash)",
        "status": "running",
        "resume_loaded": load_resume() is not None,
        "job_desc_loaded": load_job_description() is not None,
        "api_key_loaded": f"{GEMINI_API_KEY[:20]}..." if GEMINI_API_KEY else "NOT SET"
    }

@app.post("/upload-resume")
async def upload_resume(file: UploadFile = File(...)):
    content = await file.read()
    file_path = DATA_DIR / f"resume{Path(file.filename).suffix}"
    file_path.write_bytes(content)
    return {"message": "Resume uploaded", "filename": file.filename}

@app.post("/upload-job")
async def upload_job_description(file: UploadFile = File(...)):
    content = await file.read()
    (DATA_DIR / "job_description.txt").write_text(content.decode('utf-8'))
    return {"message": "Job description uploaded"}

@app.post("/save-response")
async def save_user_response(data: dict):
    """Save what user actually said for memory"""
    memory = load_memory()
    if memory and data.get("question"):
        for entry in reversed(memory):
            if entry["question"] == data["question"]:
                entry["user_response"] = data.get("user_response", "")
                break
        save_memory(memory)
    return {"message": "Response saved"}

@app.post("/answer", response_model=AnswerResponse)
async def generate_answer(request: QuestionRequest):
    import time
    request_start = time.time()
    print(f"\n[TIMING /answer] Request received at {datetime.now().strftime('%H:%M:%S.%f')[:-3]}")
    print(f"[TIMING /answer] Question: {request.question[:50]}...")
    
    if not GEMINI_API_KEY:
        raise HTTPException(status_code=500, detail="Gemini API key not configured")
    
    resume = load_resume()
    job_desc = load_job_description()
    context_prompt = build_context_prompt()
    
    # Build the prompt
    prompt = f"""{context_prompt}

=== CURRENT QUESTION ===
{request.question}

{"Additional context: " + request.context if request.context else ""}

Generate a natural, confident response the candidate should say. Also provide 3 key bullet points to remember.

Format your response as:
ANSWER:
[The full answer to say]

KEY POINTS:
- [Point 1]
- [Point 2]  
- [Point 3]
"""

    try:
        gen_start = time.time()
        model = genai.GenerativeModel(
            model_name="gemini-2.5-flash",
            system_instruction=SYSTEM_INSTRUCTION
        )
        
        response = model.generate_content(prompt)
        gen_end = time.time()
        print(f"[TIMING /answer] Gemini generation took {(gen_end - gen_start):.3f}s")
        
        full_response = response.text
        
        # Parse response
        answer = full_response
        key_points = []
        
        if "ANSWER:" in full_response and "KEY POINTS:" in full_response:
            parts = full_response.split("KEY POINTS:")
            answer = parts[0].replace("ANSWER:", "").strip()
            points_text = parts[1].strip()
            key_points = [p.strip().lstrip("- ") for p in points_text.split("\n") if p.strip().startswith("-")]
        
        # Save to memory
        save_start = time.time()
        add_to_memory(request.question, answer, request.user_response, key_points)
        save_end = time.time()
        print(f"[TIMING /answer] Save to memory took {(save_end - save_start):.3f}s")
        
        request_end = time.time()
        total_time = request_end - request_start
        print(f"[TIMING /answer] ✅ TOTAL: {total_time:.3f}s\n")
        
        return AnswerResponse(
            question=request.question,
            answer=answer,
            key_points=key_points[:3],
            resume_used=resume is not None,
            job_desc_used=job_desc is not None
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Gemini error: {str(e)}")

@app.post("/extract-and-answer")
async def extract_and_answer(request: CaptionRequest):
    """Use AI to extract questions from raw caption text and answer them"""
    import time
    global processed_caption_hashes
    
    request_start = time.time()
    print(f"\n{'='*60}")
    print(f"[TIMING] Request received at {datetime.now().strftime('%H:%M:%S.%f')[:-3]}")
    
    if not GEMINI_API_KEY:
        raise HTTPException(status_code=500, detail="Gemini API key not configured")
    
    # Create hash of caption to avoid reprocessing
    caption_hash = hash(request.caption_text[-500:])  # Hash last 500 chars
    if caption_hash in processed_caption_hashes:
        return {"questions_found": 0, "message": "Already processed"}
    
    resume = load_resume()
    job_desc = load_job_description()
    context_prompt = build_context_prompt()
    
    # Step 1: Extract questions using AI
    extraction_prompt = f"""Analyze this interview caption text and extract the interview questions being asked by the interviewer.

CAPTION TEXT:
{request.caption_text}

{f"CODE CONTEXT: {request.code_context}" if request.code_context else ""}

IMPORTANT RULES:
1. Extract ONLY questions asked by the interviewer to the candidate
2. If multiple related questions are asked together (e.g., "What issues would arise? How would you tackle them?"), KEEP THEM AS ONE COMBINED QUESTION - do NOT split them
3. Related follow-up questions asked in the same breath should be combined into a single question
4. Ignore greetings, instructions, or statements
5. Return questions exactly as spoken, fixing any obvious transcription errors
6. If no questions found, return empty list

EXAMPLES:
- "What issues would arise? How would you tackle them?" → Keep as ONE question: "What issues would arise? How would you tackle them?"
- "Tell me about your experience. What projects have you worked on?" → Keep as ONE question
- "Can you explain your approach? What challenges did you face and how did you overcome them?" → Keep as ONE question

Return ONLY a JSON array of questions, nothing else:
["combined question 1", "combined question 2", ...]

If no questions found, return: []"""

    try:
        extraction_start = time.time()
        model = genai.GenerativeModel(model_name="gemini-2.5-flash")
        
        # Extract questions
        extraction_response = model.generate_content(extraction_prompt)
        extraction_end = time.time()
        print(f"[TIMING] Question extraction took {(extraction_end - extraction_start):.3f}s")
        
        questions_text = extraction_response.text.strip()
        
        # Parse JSON array
        import re
        json_match = re.search(r'\[.*\]', questions_text, re.DOTALL)
        if not json_match:
            return {"questions_found": 0, "message": "No questions extracted"}
        
        questions = json.loads(json_match.group())
        
        if not questions:
            return {"questions_found": 0, "message": "No questions found"}
        
        # Mark as processed
        processed_caption_hashes.add(caption_hash)
        
        # Keep only last 100 hashes
        if len(processed_caption_hashes) > 100:
            processed_caption_hashes = set(list(processed_caption_hashes)[-50:])
        
        # Step 2: Answer each new question
        memory = load_memory()
        existing_questions = {m['question'].lower().strip() for m in memory}
        
        new_questions = []
        for question in questions:
            q_normalized = question.lower().strip()
            if q_normalized not in existing_questions and len(question) > 15:
                new_questions.append(question)
                existing_questions.add(q_normalized)
        
        # Generate answers for new questions
        answer_model = genai.GenerativeModel(
            model_name="gemini-2.5-flash",
            system_instruction=SYSTEM_INSTRUCTION
        )
        
        for idx, question in enumerate(new_questions, 1):
            question_start = time.time()
            print(f"\n[TIMING] Processing question {idx}/{len(new_questions)}: {question[:50]}...")
            
            answer_prompt = f"""{context_prompt}

{f"CODE BEING REVIEWED: {request.code_context}" if request.code_context else ""}

=== CURRENT QUESTION ===
{question}

Generate a natural, confident response. Also provide 3 key bullet points.

Format:
ANSWER:
[The answer]

KEY POINTS:
- [Point 1]
- [Point 2]
- [Point 3]"""

            answer_gen_start = time.time()
            response = answer_model.generate_content(answer_prompt)
            answer_gen_end = time.time()
            print(f"[TIMING]   Answer generation took {(answer_gen_end - answer_gen_start):.3f}s")
            
            full_response = response.text
            
            # Parse response
            parse_start = time.time()
            answer = full_response
            key_points = []
            
            if "ANSWER:" in full_response and "KEY POINTS:" in full_response:
                parts = full_response.split("KEY POINTS:")
                answer = parts[0].replace("ANSWER:", "").strip()
                points_text = parts[1].strip()
                key_points = [p.strip().lstrip("- ") for p in points_text.split("\n") if p.strip().startswith("-")]
            
            parse_end = time.time()
            print(f"[TIMING]   Parsing took {(parse_end - parse_start):.3f}s")
            
            # Save to memory
            save_start = time.time()
            add_to_memory(question, answer, "", key_points[:3])
            save_end = time.time()
            print(f"[TIMING]   Save to memory took {(save_end - save_start):.3f}s")
            print(f"[TIMING]   SSE push initiated")
            
            question_end = time.time()
            print(f"[TIMING] Total for question {idx}: {(question_end - question_start):.3f}s")
        
        request_end = time.time()
        total_time = request_end - request_start
        print(f"\n[TIMING] ✅ TOTAL REQUEST TIME: {total_time:.3f}s")
        print(f"[TIMING] Request completed at {datetime.now().strftime('%H:%M:%S.%f')[:-3]}")
        print(f"{'='*60}\n")
        
        return {
            "questions_found": len(new_questions),
            "questions": new_questions,
            "message": f"Extracted and answered {len(new_questions)} questions",
            "timing": {
                "total_seconds": round(total_time, 3)
            }
        }
    
    except Exception as e:
        print(f"[AI Extraction] Error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Extraction error: {str(e)}")

@app.get("/memory")
def get_memory():
    return {"conversations": load_memory()}



@app.delete("/memory")
def clear_memory():
    save_memory([])
    return {"message": "Memory cleared"}

@app.post("/frontend-visible")
async def frontend_visible(data: dict):
    """Frontend reports when a question becomes visible"""
    question = data.get("question", "")
    frontend_time = data.get("frontend_timestamp")
    backend_time = data.get("backend_timestamp")
    
    if backend_time and frontend_time:
        latency = frontend_time - backend_time
        print(f"\n[LATENCY] Question visible on frontend")
        print(f"[LATENCY]   Backend saved at: {datetime.fromtimestamp(backend_time).strftime('%H:%M:%S.%f')[:-3]}")
        print(f"[LATENCY]   Frontend showed at: {datetime.fromtimestamp(frontend_time).strftime('%H:%M:%S.%f')[:-3]}")
        print(f"[LATENCY]   ⏱️  Total latency: {latency:.3f}s ({latency*1000:.0f}ms)")
        print(f"[LATENCY]   Question: {question[:50]}...\n")
    
    return {"status": "logged"}

@app.get("/status")
def get_status():
    return {
        "resume_loaded": load_resume() is not None,
        "job_desc_loaded": load_job_description() is not None,
        "api_key_configured": bool(GEMINI_API_KEY),
        "memory_count": len(load_memory())
    }

if __name__ == "__main__":
    import uvicorn
    print("Starting Interview Assistant API (Gemini 2.5 Flash)...")
    print(f"API Key from .env: {GEMINI_API_KEY[:20]}..." if GEMINI_API_KEY else "NOT SET")
    print(f"Resume loaded: {load_resume() is not None}")
    print(f"Job description loaded: {load_job_description() is not None}")
    uvicorn.run(app, host="0.0.0.0", port=8000)
