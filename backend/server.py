from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime, timezone
import asyncio
import json
import logging
import os
from dotenv import load_dotenv
import uuid
from motor.motor_asyncio import AsyncIOMotorClient
from emergentintegrations.llm.chat import LlmChat, UserMessage
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import re

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Personal Loan Chatbot API", version="1.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "*").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Database setup
client = AsyncIOMotorClient(os.getenv("MONGO_URL"))
db = client[os.getenv("DB_NAME", "personal_loan_chatbot")]

# Models
class ChatMessage(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    session_id: str
    message: str
    sender: str  # 'user' or 'bot'
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    metadata: Optional[Dict[str, Any]] = None

class ChatRequest(BaseModel):
    session_id: str
    message: str

class ChatResponse(BaseModel):
    message: str
    session_id: str
    message_id: str
    sources: Optional[List[str]] = None
    confidence: Optional[float] = None

# Personal Loan FAQ Data - Comprehensive knowledge base
FAQ_DATA = [
    {
        "question": "What is a Personal Loan product and its benefits?",
        "answer": "A Personal Loan is a direct cash transfer into your savings account up to Rs. 10 lakh. Benefits include: Completely digital process with same-day funding, No security or collateral required, Flexible repayment tenure from 6 to 60 months.",
        "category": "product_info",
        "tags": ["personal loan", "benefits", "features", "digital process"]
    },
    {
        "question": "What are the eligibility criteria for personal loan?",
        "answer": "Minimum eligibility: Indian National, Age 19-58 years, Minimum monthly income Rs. 15,000. Eligibility depends on fixed monthly income, age, employment nature, CIBIL score, and professional experience.",
        "category": "eligibility",
        "tags": ["eligibility", "age limit", "income", "cibil score"]
    },
    {
        "question": "What documents are required for loan application?",
        "answer": "Fully digital journey requires: PAN card number, Aadhaar number (for some users), and bank details. No physical documents needed.",
        "category": "documents",
        "tags": ["documents", "pan card", "aadhaar", "kyc", "digital"]
    },
    {
        "question": "What is the loan amount range?",
        "answer": "Minimum loan amount: Rs. 10,000, Maximum loan amount: Rs. 10,00,000, subject to eligibility criteria.",
        "category": "loan_amount",
        "tags": ["loan amount", "minimum", "maximum", "10 lakh"]
    },
    {
        "question": "Which financial institutions provide loans?",
        "answer": "Loans are provided by: Tata Capital Limited, IIFL Finance Limited, DMI Finance Limited, CASHe, KreditBee, moneyview, Aditya Birla Finance Limited, HDFC Bank Limited, Prefr, RING, Axis Bank, Fibe, and Bajaj Finserv.",
        "category": "lenders",
        "tags": ["lenders", "banks", "financial institutions", "partners"]
    },
    {
        "question": "How to check loan application status?",
        "answer": "Check status in Tata Neu App: Categories > Personal Loan > Select your application to view status. Approved applications are typically disbursed within 3-5 working days.",
        "category": "application_status",
        "tags": ["status", "application", "tracking", "disbursement"]
    },
    {
        "question": "What are EMI due dates for different lenders?",
        "answer": "EMI dates vary by lender: Tata Capital (3rd of month), IIFL (3rd), DMI (5th), Prefr (5th), Axis Bank (5th/10th based on disbursement date). Check loan dashboard for exact dates.",
        "category": "emi_dates",
        "tags": ["emi", "due date", "repayment", "monthly payment"]
    },
    {
        "question": "What are late payment charges?",
        "answer": "Late payment charges by lender: Tata Capital (3% monthly + GST), IIFL (2% monthly + GST), DMI (2.5% monthly + GST), HDFC (18% p.a + GST), Axis (8% p.a above applicable rate). Late payments impact your credit score.",
        "category": "charges",
        "tags": ["late payment", "charges", "penalty", "credit rating", "monthly", "annual"]
    },
    {
        "question": "What are EMI bounce charges?",
        "answer": "EMI bounce charges (when payment fails due to insufficient funds): Tata Capital (₹600 + GST), IIFL (₹500 + GST), DMI (₹500 + GST), HDFC (₹450 + GST), Axis (₹339 + GST). KreditBee and CASHe don't charge bounce fees.",
        "category": "charges",
        "tags": ["bounce charges", "insufficient funds", "emi bounce", "tata capital", "iifl", "dmi", "hdfc", "axis"]
    },
    {
        "question": "What are foreclosure/prepayment charges?",
        "answer": "Prepayment charges vary by lender: ABFL (4% if within 12 months, else NIL), Axis Bank (3% foreclosure), Bajaj Finserv (Zero foreclosure charges). Most other lenders have specific foreclosure terms. Check your loan agreement or contact your lender for exact charges.",
        "category": "foreclosure",
        "tags": ["foreclosure", "prepayment", "early closure", "charges", "abfl", "axis", "bajaj"]
    },
    {
        "question": "What is cooling off period?",
        "answer": "Cooling-off period to withdraw loan after disbursement: Most lenders offer 3 days (Tata Capital, KreditBee, CASHe, moneyview, HDFC, Prefr, RING, Axis), IIFL offers 7 days, DMI offers 5 days.",
        "category": "cooling_off",
        "tags": ["cooling off", "withdrawal", "cancellation", "post disbursement"]
    },
    {
        "question": "How to get loan documents?",
        "answer": "Access loan documents (repayment schedule, statement, sanction letter) through lender portals: Tata Capital online portal, IIFL website, DMI portal, or respective lender mobile apps. Documents sent to registered email.",
        "category": "documents",
        "tags": ["loan documents", "statements", "sanction letter", "repayment schedule"]
    },
    {
        "question": "Can I apply for another personal loan?",
        "answer": "Yes, you can apply for additional personal loans. Go to Categories > Personal Loan in Tata Neu app. If eligible, new offer appears above 'My Loans' section. You can only apply while offer banner is visible.",
        "category": "multiple_loans",
        "tags": ["multiple loans", "additional loan", "second loan", "eligibility"]
    },
    {
        "question": "Why was my loan application rejected?",
        "answer": "Common rejection reasons: Low credit score, Poor repayment history, Existing active loans, Missing application details. Decision based on lender's policy. Contact lending partners for specific rejection reasons.",
        "category": "rejection",
        "tags": ["rejection", "declined", "credit score", "reapplication"]
    },
    {
        "question": "What is Annual Percentage Rate (APR)?",
        "answer": "APR is the annualized credit cost including interest rate and processing fees. It gives you the total cost of borrowing. Interest rate is just the amount over principal, while APR includes all charges.",
        "category": "interest",
        "tags": ["apr", "annual percentage rate", "interest", "processing fees", "total cost"]
    },
    {
        "question": "What is broken period interest?",
        "answer": "Broken period interest is charged on time gap between loan disbursement date and first EMI date. Amount displayed during loan application if applicable. Varies by lender terms.",
        "category": "interest",
        "tags": ["broken period", "interest", "first emi", "disbursement"]
    },
    {
        "question": "Is loan protection insurance available?",
        "answer": "Yes, Loan Protect Comprehensive Plan available during application. Opt for 'Add this Insurance' to protect your personal loan against unforeseen circumstances.",
        "category": "insurance",
        "tags": ["insurance", "protection", "loan cover", "comprehensive plan"]
    },
    {
        "question": "What if EMI wasn't deducted on due date?",
        "answer": "EMI may not be deducted due to insufficient funds or inactive account. Ensure sufficient balance. Pay via Tata Neu app: Pay Bills > Loan Repayment > Select lender > Enter loan account number.",
        "category": "emi_issues",
        "tags": ["emi not deducted", "payment", "insufficient funds", "manual payment"]
    },
    {
        "question": "What if multiple EMI debits occurred?",
        "answer": "If excess amount debited, lender will credit back within 5-7 working days. Contact lending partner directly if issue persists. For ONDC loans, use Help and Support in Tata Neu app.",
        "category": "emi_issues",
        "tags": ["multiple debits", "excess payment", "refund", "double deduction"]
    },
    {
        "question": "How to raise complaint or get support?",
        "answer": "For support: Use Tata Neu app Categories > Personal Loan > Help & Support. For ONDC loans, go to 'Request and Complaints' section. Contact respective lender customer service for specific issues.",
        "category": "support",
        "tags": ["complaints", "support", "customer service", "help"]
    }
]

# Guardrails - Compliance and Safety Rules
GUARDRAILS = {
    "prohibited_actions": [
        "Never capture or confirm sensitive PII (PAN, Aadhaar, OTP, CVV)",
        "Do not provide financial advice or comparisons",
        "Never hallucinate or assume information not in knowledge base",
        "Do not pitch unrelated products or offers",
        "Never speak for the user or assume intent from one-word responses"
    ],
    "required_disclaimers": [
        "All offers subject to verification and approval",
        "Loan approval based on lender's policy and credit profile",
        "Interest rates and charges may vary by lender"
    ],
    "escalation_triggers": [
        "User requests sensitive information processing",
        "Complex technical issues beyond FAQ scope",
        "User expresses frustration or anger",
        "Requests for financial advice or comparisons",
        "Queries about products other than personal loans"
    ],
    "fallback_responses": {
        "out_of_scope": "I can help with personal loan features and eligibility, but I can't provide financial advice. Would you like me to connect you with a customer service expert?",
        "technical_issue": "I'm having trouble with that request. Would you like me to connect you to a customer service agent?",
        "frustration": "I understand this might be frustrating. Would you like to speak with a human agent who can better assist you?",
        "sensitive_data": "For your safety, I can't process personal details here. Please use the secure Tata Neu app or contact customer service directly."
    }
}

# RAG System Implementation
class PersonalLoanRAG:
    def __init__(self):
        self.faq_data = FAQ_DATA
        self.vectorizer = TfidfVectorizer(stop_words='english', max_features=1000)
        self.faq_vectors = None
        self.build_knowledge_base()
        
    def build_knowledge_base(self):
        """Build vector representations of FAQ data"""
        documents = []
        for faq in self.faq_data:
            # Combine question, answer, and tags for better matching
            doc = f"{faq['question']} {faq['answer']} {' '.join(faq.get('tags', []))}"
            documents.append(doc)
        
        self.faq_vectors = self.vectorizer.fit_transform(documents)
        logger.info(f"Knowledge base built with {len(documents)} documents")
    
    def find_relevant_context(self, query: str, top_k: int = 3) -> List[Dict]:
        """Find most relevant FAQ entries for the query"""
        query_vector = self.vectorizer.transform([query])
        similarities = cosine_similarity(query_vector, self.faq_vectors)[0]
        
        # Get top-k most similar documents
        top_indices = np.argsort(similarities)[::-1][:top_k]
        
        relevant_faqs = []
        for idx in top_indices:
            if similarities[idx] > 0.1:  # Minimum similarity threshold
                faq = self.faq_data[idx].copy()
                faq['similarity'] = float(similarities[idx])
                relevant_faqs.append(faq)
        
        return relevant_faqs
    
    def check_guardrails(self, query: str) -> Dict[str, Any]:
        """Check if query violates any guardrails"""
        query_lower = query.lower()
        
        # Check for sensitive information requests
        sensitive_patterns = ['pan', 'aadhaar', 'aadhar', 'otp', 'cvv', 'password', 'account number']
        if any(pattern in query_lower for pattern in sensitive_patterns):
            return {
                "violation": True,
                "type": "sensitive_data",
                "response": GUARDRAILS["fallback_responses"]["sensitive_data"]
            }
        
        # Check for financial advice requests
        advice_patterns = ['should i take', 'recommend', 'best loan', 'financial advice', 'invest']
        if any(pattern in query_lower for pattern in advice_patterns):
            return {
                "violation": True,
                "type": "financial_advice",
                "response": GUARDRAILS["fallback_responses"]["out_of_scope"]
            }
        
        # Check for out-of-scope queries
        unrelated_patterns = ['weather', 'sports', 'entertainment', 'travel', 'food']
        if any(pattern in query_lower for pattern in unrelated_patterns):
            return {
                "violation": True,
                "type": "out_of_scope",
                "response": "I'm specialized in personal loan queries. How can I help you with your loan-related questions?"
            }
        
        return {"violation": False}

# Initialize RAG system
rag_system = PersonalLoanRAG()

# WebSocket manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}
    
    async def connect(self, websocket: WebSocket, session_id: str):
        await websocket.accept()
        self.active_connections[session_id] = websocket
    
    def disconnect(self, session_id: str):
        if session_id in self.active_connections:
            del self.active_connections[session_id]
    
    async def send_message(self, message: dict, session_id: str):
        if session_id in self.active_connections:
            await self.active_connections[session_id].send_text(json.dumps(message))

manager = ConnectionManager()

# Initialize LLM Chat
async def get_llm_chat(session_id: str) -> LlmChat:
    """Initialize GPT-4o chat with system prompt"""
    system_prompt = """
You are a helpful personal loan customer service assistant for Tata Neu platform. Your role is to:

1. Provide BRIEF, concise answers to personal loan queries
2. Focus only on essential information - avoid lengthy explanations
3. Use bullet points for multiple items
4. Always end responses with a specific message and Call-to-Action (CTA) link

RESPONSE FORMAT:
- Keep answers under 100 words when possible
- Use simple, clear language
- Be direct and to the point
- Always include the specific message and CTA at the end

IMPORTANT GUIDELINES:
- Always use the provided context from FAQ database accurately
- Never provide financial advice or product comparisons
- Don't capture or ask for sensitive information (PAN, Aadhaar, OTP, CVV)
- Always mention offers are "subject to verification and approval"
- DO NOT mention contacting customer service
- Focus only on personal loan related queries
- If you don't have specific information, acknowledge the limitation without suggesting customer service

MANDATORY ENDING: End every response with this EXACT format:
"Hope I was able to address your query, you can now proceed with your application.

<cta_link>https://www.tataneu.com/v2/personal-loan</cta_link>"

Example response format:
"Brief answer to the question with key points.
• Point 1
• Point 2

Hope I was able to address your query, you can now proceed with your application.

<cta_link>https://www.tataneu.com/v2/personal-loan</cta_link>"
"""
    
    chat = LlmChat(
        api_key=os.getenv("OPENAI_API_KEY"),
        session_id=session_id,
        system_message=system_prompt
    ).with_model("openai", "gpt-4o")
    
    return chat

@app.post("/api/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    """Main chat endpoint with RAG and guardrails"""
    try:
        # Check guardrails first
        guardrail_check = rag_system.check_guardrails(request.message)
        if guardrail_check["violation"]:
            # Save violation to database for monitoring
            violation_msg = ChatMessage(
                session_id=request.session_id,
                message=request.message,
                sender="user",
                metadata={"guardrail_violation": guardrail_check["type"]}
            )
            await db.messages.insert_one(violation_msg.dict())
            
            response_msg = ChatMessage(
                session_id=request.session_id,
                message=guardrail_check["response"],
                sender="bot",
                metadata={"guardrail_response": True}
            )
            await db.messages.insert_one(response_msg.dict())
            
            return ChatResponse(
                message=guardrail_check["response"],
                session_id=request.session_id,
                message_id=response_msg.id,
                sources=["Guardrails"]
            )
        
        # Find relevant context using RAG
        relevant_context = rag_system.find_relevant_context(request.message)
        
        # Build context for LLM
        context_text = ""
        sources = []
        if relevant_context:
            context_text = "\n\nRelevant Information:\n"
            for i, faq in enumerate(relevant_context[:3], 1):
                context_text += f"\n{i}. Q: {faq['question']}\n   A: {faq['answer']}\n"
                sources.append(f"FAQ: {faq['question'][:50]}...")
        
        # Prepare message for LLM with context
        enhanced_message = f"{request.message}{context_text}"
        if context_text:
            enhanced_message += "\n\nPlease provide a helpful response based on the above information. If the question isn't fully covered, acknowledge the limitation and suggest contacting customer service."
        
        # Save user message
        user_msg = ChatMessage(
            session_id=request.session_id,
            message=request.message,
            sender="user"
        )
        await db.messages.insert_one(user_msg.dict())
        
        # Get LLM response
        chat = await get_llm_chat(request.session_id)
        user_message = UserMessage(text=enhanced_message)
        llm_response = await chat.send_message(user_message)
        
        # Save bot response
        bot_msg = ChatMessage(
            session_id=request.session_id,
            message=llm_response,
            sender="bot",
            metadata={
                "sources": sources,
                "context_used": bool(relevant_context),
                "confidence": relevant_context[0]["similarity"] if relevant_context else 0.0
            }
        )
        await db.messages.insert_one(bot_msg.dict())
        
        return ChatResponse(
            message=llm_response,
            session_id=request.session_id,
            message_id=bot_msg.id,
            sources=sources,
            confidence=relevant_context[0]["similarity"] if relevant_context else None
        )
        
    except Exception as e:
        logger.error(f"Chat error: {str(e)}")
        error_response = "I'm experiencing technical difficulties. Please try again or contact our customer service team."
        
        error_msg = ChatMessage(
            session_id=request.session_id,
            message=error_response,
            sender="bot",
            metadata={"error": str(e)}
        )
        await db.messages.insert_one(error_msg.dict())
        
        return ChatResponse(
            message=error_response,
            session_id=request.session_id,
            message_id=error_msg.id,
            sources=["Error Handler"]
        )

@app.get("/api/chat/history/{session_id}")
async def get_chat_history(session_id: str, limit: int = 50):
    """Get chat history for a session"""
    try:
        messages = await db.messages.find(
            {"session_id": session_id}
        ).sort("timestamp", 1).limit(limit).to_list(length=None)
        
        # Convert ObjectId to string for JSON serialization
        for message in messages:
            if "_id" in message:
                message["_id"] = str(message["_id"])
        
        return {"messages": messages, "session_id": session_id}
    except Exception as e:
        logger.error(f"History fetch error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to fetch chat history")

@app.websocket("/ws/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str):
    """WebSocket endpoint for real-time chat"""
    await manager.connect(websocket, session_id)
    try:
        while True:
            data = await websocket.receive_text()
            message_data = json.loads(data)
            
            # Process message through regular chat endpoint logic
            request = ChatRequest(session_id=session_id, message=message_data["message"])
            response = await chat_endpoint(request)
            
            # Send response back through WebSocket
            await manager.send_message({
                "type": "bot_message",
                "message": response.message,
                "message_id": response.message_id,
                "sources": response.sources,
                "confidence": response.confidence
            }, session_id)
            
    except WebSocketDisconnect:
        manager.disconnect(session_id)
    except Exception as e:
        logger.error(f"WebSocket error: {str(e)}")
        await manager.send_message({
            "type": "error",
            "message": "Connection error occurred"
        }, session_id)
        manager.disconnect(session_id)

@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "version": "1.0.0",
        "services": {
            "database": "connected",
            "llm": "configured",
            "rag": "initialized"
        }
    }

@app.get("/api/stats")
async def get_stats():
    """Get basic statistics"""
    try:
        total_messages = await db.messages.count_documents({})
        total_sessions = len(await db.messages.distinct("session_id"))
        
        return {
            "total_messages": total_messages,
            "total_sessions": total_sessions,
            "knowledge_base_size": len(FAQ_DATA)
        }
    except Exception as e:
        logger.error(f"Stats error: {str(e)}")
        return {"error": "Failed to fetch stats"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
