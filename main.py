# main.py

# =============================================================================
# SECTION 1: IMPORTS
# Import necessary tools from libraries.
# - FastAPI: The main web framework.
# - httpx: For sending HTTP requests to the Ollama server.
# - StaticFiles: For serving HTML, CSS, and JS files.
# - SQLModel: For interacting with the database.
# - typing: For providing type hints like List.
# =============================================================================
import httpx
from typing import List, Optional
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from sqlmodel import Field, Session, SQLModel, create_engine, select, JSON, Column

# =============================================================================
# SECTION 2: DATABASE SETUP
# Configure the connection to our SQLite database file.
# =============================================================================
sqlite_file_name = "database.db"
sqlite_url = f"sqlite:///{sqlite_file_name}"
engine = create_engine(sqlite_url, echo=True)

# =============================================================================
# SECTION 3: DATA MODELS
# Define the structure (schema) of our data tables. These are blueprints.
# =============================================================================
class QuestionSet(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    industryKeyword: str = Field(index=True, unique=True)
    questions: List[str] = Field(sa_column=Column(JSON))

class UpdatePayload(SQLModel):
    questions: List[str]

def create_db_and_tables():
    SQLModel.metadata.create_all(engine)

# =============================================================================
# SECTION 4: FASTAPI APPLICATION
# Create the main application instance and define API endpoints (routes).
# =============================================================================
app = FastAPI()

@app.on_event("startup")
def on_startup():
    create_db_and_tables()

# --- API ENDPOINT TO CREATE a new QuestionSet ---
@app.post("/api/questions", response_model=QuestionSet)
def create_question_set(question_set: QuestionSet):
    with Session(engine) as session:
        # Check if industry already exists
        existing = session.exec(
            select(QuestionSet).where(QuestionSet.industryKeyword == question_set.industryKeyword)
        ).first()
        
        if existing:
            raise HTTPException(
                status_code=400, 
                detail=f"Industry '{question_set.industryKeyword}' already exists in the database. Use PUT /api/questions/{question_set.industryKeyword} to update it, or choose a different industry name."
            )
        
        session.add(question_set)
        session.commit()
        session.refresh(question_set)
        return question_set

# --- API ENDPOINT TO READ a QuestionSet (Exact Match Only) ---
# NOTE: This is the original, simple GET endpoint. It's used for direct lookups.
@app.get("/api/questions", response_model=QuestionSet)
def read_question_set(industry: str):
    with Session(engine) as session:
        statement = select(QuestionSet).where(QuestionSet.industryKeyword == industry)
        result = session.exec(statement).first()
        if not result:
            raise HTTPException(status_code=404, detail="Industry not found")
        return result

# --- Helper function to communicate with the Ollama API for similarity matching ---
async def ask_llama_for_similar_industry(target_industry: str, available_industries: List[str]) -> str:
    ollama_api_url = "http://127.0.0.1:11434/api/generate"
    prompt = f"Given these industries: {', '.join(available_industries)}. Which is most similar to '{target_industry}'? Answer with ONLY the industry name, nothing else."
    payload = {"model": "llama3:8b", "prompt": prompt, "stream": False}
    
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(ollama_api_url, json=payload)
            response.raise_for_status()
            result = response.json()
            suggested = result.get("response", "").strip()
            
            # Validate the AI's suggestion is actually in our list
            if suggested in available_industries:
                print(f"AI suggested '{suggested}'. Fetching that instead.")
                return suggested
            else:
                print(f"AI suggested '{suggested}' but it's not in our list. Ignoring.")
                return None
                
    except httpx.HTTPError as e:
        print(f"Error calling Ollama: {e}")
        return None
    except Exception as e:
        print(f"Unexpected error with AI: {e}")
        return None

# --- Helper function to generate supply chain questions using Ollama ---
async def generate_supply_chain_questions(industry: str) -> List[str]:
    ollama_api_url = "http://127.0.0.1:11434/api/generate"
    prompt = f"""Generate exactly 7 supply chain and logistics discovery questions for the {industry} industry.

Focus on:
- Inventory management
- Procurement and sourcing
- Transportation and distribution
- Demand forecasting
- Supplier relationships
- Lead times
- Warehouse operations
- Supply chain visibility

Return ONLY the questions, one per line, numbered 1-7. Do not include any additional text or explanations."""

    payload = {"model": "llama3:8b", "prompt": prompt, "stream": False}
    
    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(ollama_api_url, json=payload)
            response.raise_for_status()
            result = response.json()
            generated_text = result.get("response", "").strip()
            
            # Parse the response to extract questions
            lines = generated_text.split('\n')
            questions = []
            
            for line in lines:
                line = line.strip()
                # Remove numbering (1., 2., etc.) and clean up
                if line and len(line) > 5:
                    # Remove common prefixes like "1.", "1)", etc.
                    cleaned = line.lstrip('0123456789.)- \t')
                    if cleaned and len(cleaned) > 10:
                        questions.append(cleaned)
            
            # Return exactly 7 questions
            return questions[:7]
                
    except httpx.HTTPError as e:
        print(f"Error calling Ollama for question generation: {e}")
        return []
    except Exception as e:
        print(f"Unexpected error generating questions: {e}")
        return []


# --- CORRECTED API ENDPOINT TO SEARCH for questions with AI Generation ---
@app.get("/api/search")
async def search_question_set(industry: str):
    # Always generate fresh questions using AI - no database lookup
    print(f"Generating fresh questions for '{industry}' using AI...")
    generated_questions = await generate_supply_chain_questions(industry)
    
    if not generated_questions or len(generated_questions) < 7:
        raise HTTPException(
            status_code=500, 
            detail=f"Could not generate sufficient questions for '{industry}'. Please try again."
        )
    
    print(f"Generated {len(generated_questions)} questions for '{industry}'")
    
    return {
        "industryKeyword": industry,
        "questions": generated_questions,
        "generatedByAI": True
    }

# --- API ENDPOINT TO UPDATE an existing QuestionSet ---
@app.put("/api/questions/{industry_keyword}", response_model=QuestionSet)
def update_question_set(industry_keyword: str, payload: UpdatePayload):
    with Session(engine) as session:
        db_question_set = session.exec(select(QuestionSet).where(QuestionSet.industryKeyword == industry_keyword)).first()
        if not db_question_set:
            raise HTTPException(status_code=404, detail="Industry not found")
        db_question_set.questions = payload.questions
        session.add(db_question_set)
        session.commit()
        session.refresh(db_question_set)
        return db_question_set

# --- API ENDPOINT TO LIST all industry keywords ---
@app.get("/api/industries", response_model=List[str])
def get_industries():
    with Session(engine) as session:
        keywords = session.exec(select(QuestionSet.industryKeyword)).all()
        return keywords

# --- SERVING THE FRONT-END ---
app.mount("/", StaticFiles(directory="public", html=True), name="public")