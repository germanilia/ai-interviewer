#!/usr/bin/env python3
"""
Script to populate sample data (questions, interviews, candidates, prompts) 
without checking for existing users.
"""
import logging
import sys
import os
from datetime import datetime, timedelta

# Add the app directory to Python path
sys.path.insert(0, '/app')

from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from app.models.user import User, UserRole
from app.models.candidate import Candidate
from app.models.interview import (
    Interview, Question, InterviewQuestion,
    QuestionImportance, QuestionCategory, InterviewQuestionStatus
)
from app.models.custom_prompt import CustomPrompt, PromptType
from app.schemas.interview import generate_pass_key
from app.db import SessionLocal

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def get_admin_user(db: Session) -> User:
    """Get the first admin user from the database"""
    admin_user = db.query(User).filter(User.role == UserRole.ADMIN).first()
    if not admin_user:
        # If no admin, get the first user
        admin_user = db.query(User).first()
    if not admin_user:
        raise Exception("No users found in database")
    return admin_user

def populate_sample_data():
    """Populate database with sample data"""
    db = SessionLocal()
    try:
        logger.info("Starting to populate sample data...")
        
        # Get admin user
        admin_user = get_admin_user(db)
        logger.info(f"Using user {admin_user.email} as creator")
        
        # Check what already exists
        existing_questions = db.query(Question).count()
        existing_interviews = db.query(Interview).count()
        existing_candidates = db.query(Candidate).count()
        existing_prompts = db.query(CustomPrompt).count()
        
        logger.info(f"Current data: {existing_questions} questions, {existing_interviews} interviews, {existing_candidates} candidates, {existing_prompts} prompts")
        
        # 1. Create Questions if none exist
        if existing_questions == 0:
            logger.info("Creating sample questions...")
            create_sample_questions(db, admin_user)
        else:
            logger.info(f"Questions already exist ({existing_questions}), skipping")
            
        # 2. Create Interviews if none exist
        if existing_interviews == 0:
            logger.info("Creating sample interviews...")
            create_sample_interviews(db, admin_user)
        else:
            logger.info(f"Interviews already exist ({existing_interviews}), skipping")
            
        # 3. Create Candidates if none exist
        if existing_candidates == 0:
            logger.info("Creating sample candidates...")
            create_sample_candidates(db, admin_user)
        else:
            logger.info(f"Candidates already exist ({existing_candidates}), skipping")
            
        # 4. Create Custom Prompts if none exist
        if existing_prompts == 0:
            logger.info("Creating default prompts...")
            create_default_prompts(db, admin_user)
        else:
            logger.info(f"Custom prompts already exist ({existing_prompts}), skipping")
            
        db.commit()
        logger.info("Sample data population completed successfully!")
        
        # Final count
        final_questions = db.query(Question).count()
        final_interviews = db.query(Interview).count()
        final_candidates = db.query(Candidate).count()
        final_prompts = db.query(CustomPrompt).count()
        
        logger.info(f"Final data: {final_questions} questions, {final_interviews} interviews, {final_candidates} candidates, {final_prompts} prompts")
        
    except Exception as e:
        db.rollback()
        logger.error(f"Error populating sample data: {e}")
        return False
    finally:
        db.close()
    
    return True

def create_sample_questions(db: Session, admin_user: User):
    """Create sample integrity questions"""
    # Sample questions for integrity interviews
    SAMPLE_QUESTIONS = [
        # Criminal Background Questions
        {
            "title": "גילוי עבר פלילי",
            "question_text": "האם נגדך הוגש אי פעם כתב אישום או הורשעת בעבירה כלשהי, כולל עבירות פליליות וגם עבירות משמעת?",
            "instructions": "שאלה חובה הדורשת תשובה מלאה. בדקו אם התשובה נמנעת או לא מלאה.",
            "importance": QuestionImportance.MANDATORY,
            "category": QuestionCategory.CRIMINAL_BACKGROUND
        },
        {
            "title": "בעיות משפטיות תלויות ועומדות",
            "question_text": "האם אתה נתון כרגע לחקירה משטרתית, הליכים משפטיים או חקירות?",
            "instructions": "בדקו פרטים אם מוזכרים נושאים משפטיים. חפשו עקביות בתשובות.",
            "importance": QuestionImportance.MANDATORY,
            "category": QuestionCategory.CRIMINAL_BACKGROUND
        },
        # Drug Use Questions
        {
            "title": "היסטוריית שימוש בחומרים",
            "question_text": "האם אתה משתמש כרגע או השתמשת בסמים לא חוקיים? אנא היה כנה לגבי ההיסטוריה שלך.",
            "instructions": "העריכו סיכון נוכחי וכנות. המשיכו עם כל הודאה בשאלות על תדירות.",
            "importance": QuestionImportance.MANDATORY,
            "category": QuestionCategory.DRUG_USE
        },
        # Ethics Questions
        {
            "title": "גניבה ואי יושר",
            "question_text": "האם לקחת אי פעם משהו שלא השייך לך ממעסיק, עמית לעבודה או לקוח?",
            "instructions": "קריטי לתפקידים עם גישה לחפצי ערך או מידע רגיש. בדקו פרטים ונסיבות.",
            "importance": QuestionImportance.MANDATORY,
            "category": QuestionCategory.ETHICS
        },
        {
            "title": "הונאה והטעיה",
            "question_text": "האם זייפת אי פעם מסמכים, שיקרת בבקשות או התעסקת בכל צורה של הונאה?",
            "instructions": "חיוני להערכת יושרה. חפשו דפוסים של הטעיה וכנות נוכחית.",
            "importance": QuestionImportance.MANDATORY,
            "category": QuestionCategory.ETHICS
        },
        # Dismissals Questions
        {
            "title": "היסטוריית פיטורים מעבודה",
            "question_text": "האם פוטרת אי פעם, הופסקה העסקתך או התבקשת להתפטר מעבודה?",
            "instructions": "חפשו דפוסים של פיטורים, קבלת אחריות ולקחים שנלמדו.",
            "importance": QuestionImportance.MANDATORY,
            "category": QuestionCategory.DISMISSALS
        },
        # Trustworthiness Questions
        {
            "title": "אמון ואחריות",
            "question_text": "תן דוגמה למצב שבו מישהו בטח בך עם משהו חשוב. איך התמודדת עם האחריות הזו?",
            "instructions": "העריכו הבנה של אמון ואחריות. חפשו דוגמאות קונקרטיות.",
            "importance": QuestionImportance.ASK_ONCE,
            "category": QuestionCategory.TRUSTWORTHINESS
        },
        {
            "title": "טעויות וחרטה",
            "question_text": "תאר זמן שבו עשית משהו לא נכון בעבודה או בחיים האישיים. איך התמודדת עם זה?",
            "instructions": "העריכו יכולת לקחת אחריות, להכיר בטעויות וללמוד מהן.",
            "importance": QuestionImportance.ASK_ONCE,
            "category": QuestionCategory.TRUSTWORTHINESS
        }
    ]
    
    created_questions = []
    for question_data in SAMPLE_QUESTIONS:
        question = Question(
            title=question_data["title"],
            question_text=question_data["question_text"],
            instructions=question_data["instructions"],
            importance=question_data["importance"],
            category=question_data["category"],
            created_by_user_id=admin_user.id
        )
        db.add(question)
        created_questions.append(question)
    
    db.flush()
    logger.info(f"Created {len(created_questions)} sample questions")

def create_sample_interviews(db: Session, admin_user: User):
    """Create sample interviews with job information"""
    SAMPLE_JOBS = [
        {
            "title": "מאבטח",
            "description": "אחראי על שמירת הביטחון והבטיחות במתחם, מעקב אחר ציוד מעקב והבטחת עמידה בפרוטוקולי אבטחה.",
            "department": "אבטחה וביטחון"
        },
        {
            "title": "אנליסט פיננסי",
            "description": "ניתוח נתונים פיננסיים, הכנת דוחות ומתן המלצות לקבלת החלטות השקעה.",
            "department": "כספים"
        },
        {
            "title": "נציג שירות לקוחות",
            "description": "טיפול בפניות לקוחות, פתרון תלונות ושמירה על יחסי לקוחות חיוביים.",
            "department": "שירות לקוחות"
        }
    ]
    
    def get_default_initial_greeting(language: str) -> str:
        if language == "Hebrew":
            return "שלום {candidate_name}, ברוך הבא לראיון שלך עבור תפקיד {interview_title}. איך אתה מרגיש היום?"
        else:
            return "Hello {candidate_name}, welcome to your interview for the {interview_title} position. How are you feeling today?"
    
    created_interviews = []
    for job_data in SAMPLE_JOBS:
        interview = Interview(
            job_title=job_data["title"],
            job_description=job_data["description"],
            job_department=job_data["department"],
            language="Hebrew",
            initial_greeting=get_default_initial_greeting("Hebrew"),
            created_by_user_id=admin_user.id
        )
        db.add(interview)
        created_interviews.append(interview)
    
    db.flush()
    
    # Assign questions to interviews
    questions = db.query(Question).all()
    if questions:
        for interview in created_interviews:
            # Assign 2-3 questions per interview
            questions_to_assign = questions[:3]  # Take first 3 questions
            for i, question in enumerate(questions_to_assign):
                interview_question = InterviewQuestion(
                    interview_id=interview.id,
                    question_id=question.id,
                    status=InterviewQuestionStatus.PENDING,
                    order_index=i + 1,
                    question_text_snapshot=question.question_text
                )
                db.add(interview_question)
    
    db.flush()
    logger.info(f"Created {len(created_interviews)} sample interviews with assigned questions")

def create_sample_candidates(db: Session, admin_user: User):
    """Create sample candidates"""
    SAMPLE_CANDIDATES = [
        {
            "first_name": "יוסף",
            "last_name": "כהן",
            "email": "yosef.cohen@email.com",
            "phone": "+972-54-1234567"
        },
        {
            "first_name": "רחל",
            "last_name": "לוי",
            "email": "rachel.levi@email.com",
            "phone": "+972-52-1234568"
        },
        {
            "first_name": "דוד",
            "last_name": "אברהם",
            "email": "david.abraham@email.com",
            "phone": "+972-53-1234569"
        },
        {
            "first_name": "מרים",
            "last_name": "יוסף",
            "email": "miriam.yosef@email.com",
            "phone": "+972-54-1234570"
        },
        {
            "first_name": "אליעזר",
            "last_name": "גולדברג",
            "email": "eliezer.goldberg@email.com",
            "phone": "+972-52-1234571"
        }
    ]
    
    # Get available interviews
    interviews = db.query(Interview).all()
    if not interviews:
        logger.warning("No interviews found, creating candidates without interview assignment")
    
    created_candidates = []
    for i, candidate_data in enumerate(SAMPLE_CANDIDATES):
        # Assign candidates to interviews in round-robin fashion
        interview_id = None
        if interviews:
            interview = interviews[i % len(interviews)]
            interview_id = interview.id
            
        candidate = Candidate(
            first_name=candidate_data["first_name"],
            last_name=candidate_data["last_name"],
            email=candidate_data["email"],
            phone=candidate_data["phone"],
            interview_id=interview_id,
            pass_key=generate_pass_key(),
            created_by_user_id=admin_user.id
        )
        db.add(candidate)
        created_candidates.append(candidate)
    
    db.flush()
    logger.info(f"Created {len(created_candidates)} sample candidates")

def create_default_prompts(db: Session, admin_user: User):
    """Create default custom prompts"""
    DEFAULT_PROMPTS = [
        {
            "prompt_type": PromptType.EVALUATION,
            "name": "Default Evaluation Prompt",
            "content": """Your task is to generate appropriate interview responses based on the conversation context and current question.

Guidelines:
1. Generate natural, conversational responses that guide the interview forward
2. Ask follow-up questions when appropriate
3. Maintain a professional but friendly tone
4. Focus on the current question while considering the overall interview context
5. Encourage detailed responses from candidates

Response format:
- reasoning: Your analysis of the conversation and response strategy
- response: The actual response to send to the candidate
- was_question_answered: Whether the current question was sufficiently answered
- answered_question_index: Index of the question that was answered (if applicable)""",
            "description": "Default prompt for initial response generation using evaluation model",
            "is_active": True
        },
        {
            "prompt_type": PromptType.JUDGE,
            "name": "Default Judge Prompt", 
            "content": """Your task is to evaluate and refine interview responses for final delivery.

Guidelines:
1. Review the initial response for appropriateness and effectiveness
2. Ensure the response maintains interview flow and professionalism
3. Verify that sensitive topics are handled appropriately
4. Refine language for clarity and engagement
5. Ensure responses align with interview objectives""",
            "description": "Default prompt for final response evaluation and refinement using judge model",
            "is_active": True
        }
    ]
    
    created_prompts = []
    for prompt_data in DEFAULT_PROMPTS:
        prompt = CustomPrompt(
            prompt_type=prompt_data["prompt_type"],
            name=prompt_data["name"],
            content=prompt_data["content"],
            description=prompt_data["description"],
            is_active=prompt_data["is_active"],
            created_by_user_id=admin_user.id
        )
        db.add(prompt)
        created_prompts.append(prompt)
    
    db.flush()
    logger.info(f"Created {len(created_prompts)} default prompts")

if __name__ == "__main__":
    if not populate_sample_data():
        logger.error("Failed to populate sample data")
        sys.exit(1)
    
    logger.info("Sample data populated successfully!")
    sys.exit(0)
