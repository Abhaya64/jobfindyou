from flask import Flask, render_template, redirect, url_for, request, flash, jsonify, session
from flask_login import LoginManager, login_user,logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
import config
from extensions import db
from learnings_data import learnings_videos
import json
import os
from uuid import uuid4
from werkzeug.utils import secure_filename
from flask_migrate import Migrate
import smtplib
from email.mime.text import MIMEText
from random import randint
import re
from PIL import Image
from datetime import datetime
import logging

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)

# Explicitly load .env file from the app's root directory
from dotenv import load_dotenv
import os
env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.env')
load_dotenv(env_path)

app.config.from_object(config.Config)

# Folder to store uploaded images
app.config['UPLOAD_FOLDER'] = os.path.join(app.root_path, 'static', 'uploads')
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Initialize extensions
db.init_app(app)
migrate = Migrate(app, db)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# Import models AFTER db is initialized
from models.user import User
from models.post import Post
from models.job import Job
from models.notifications import Notification  # ✅ Import here instead of models.__init__

# Ensure tables are created
with app.app_context():
    db.create_all()

# Verify email configuration on startup
print("=" * 50)
print("EMAIL CONFIGURATION CHECK:")
print(f"SENDER_EMAIL: {app.config.get('SENDER_EMAIL', 'NOT SET')}")
print(f"EMAIL_APP_PASSWORD: {'SET' if app.config.get('EMAIL_APP_PASSWORD') else 'NOT SET'}")
print("=" * 50)

# ------------------ Job Data Placeholder ------------------
# You will fill this with all fields later (IT, Engineering, Healthcare, etc.)
jobs_data = {
    "Information Technology": [
        {"title": "Full Stack Developer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/full-stack-developer-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Full-Stack-Developer-jobs.html"}]},
        {"title": "DevOps Engineer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/devops-engineer-jobs/"}, {"name": "Dice", "url": "https://www.dice.com/jobs/q-DevOps-jobs"}]},
        {"title": "Frontend Developer", "links": [{"name": "Stack Overflow", "url": "https://stackoverflow.com/jobs?q=frontend"}, {"name": "Dice", "url": "https://www.dice.com/jobs/q-Frontend-Developer-jobs"}]},
        {"title": "Backend Developer", "links": [{"name": "Indeed", "url": "https://www.indeed.com/q-Backend-Developer-jobs.html"}, {"name": "Glassdoor", "url": "https://www.glassdoor.com/Job/backend-developer-jobs-SRCH_KO0,17.htm"}]},
        {"title": "Data Scientist", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/data-scientist-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Data-Scientist-jobs.html"}]},
        {"title": "Data Analyst", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/data-analyst-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Data-Analyst-jobs.html"}]},
        {"title": "Machine Learning Engineer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/machine-learning-engineer-jobs/"}, {"name": "AngelList", "url": "https://angel.co/jobs"}]},
        {"title": "Cloud Engineer", "links": [{"name": "Dice", "url": "https://www.dice.com/jobs/q-Cloud-Engineer-jobs"}, {"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/cloud-architect-jobs/"}]},
        {"title": "Cybersecurity Analyst", "links": [{"name": "Indeed", "url": "https://www.indeed.com/q-Cybersecurity-jobs.html"}, {"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/cybersecurity-jobs/"}]},
        {"title": "Mobile App Developer", "links": [{"name": "Stack Overflow", "url": "https://stackoverflow.com/jobs?q=mobile+developer"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Mobile-App-Developer-jobs.html"}]},
        {"title": "UI/UX Designer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/ui-ux-designer-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-UX-Designer-jobs.html"}]},
        {"title": "IT Support Specialist", "links": [{"name": "Indeed", "url": "https://www.indeed.com/q-IT-Support-jobs.html"}, {"name": "Glassdoor", "url": "https://www.glassdoor.com/Job/it-support-jobs-SRCH_KO0,10.htm"}]},
        {"title": "Network Engineer", "links": [{"name": "Dice", "url": "https://www.dice.com/jobs/q-Network-Engineer-jobs"}, {"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/network-engineer-jobs/"}]},
        {"title": "Database Administrator", "links": [{"name": "Indeed", "url": "https://www.indeed.com/q-Database-Administrator-jobs.html"}, {"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/database-administrator-jobs/"}]},
        {"title": "QA / Test Engineer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/qa-engineer-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-QA-Tester-jobs.html"}]},
        {"title": "Game Developer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/game-developer-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Game-Developer-jobs.html"}]},
        {"title": "Blockchain Developer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/blockchain-developer-jobs/"}, {"name": "AngelList", "url": "https://angel.co/jobs"}]},
        {"title": "Product Manager (Tech)", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/product-manager-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Product-Manager-jobs.html"}]},
        {"title": "AI Engineer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/ai-engineer-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Deep-Learning-Engineer-jobs.html"}]},
        {"title": "Software Engineer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/software-engineer-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Software-Developer-jobs.html"}]}
    ],  
    "Engineering": [
        {"title": "Mechanical Engineer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/mechanical-engineer-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Mechanical-Engineer-jobs.html"}]},
        {"title": "Civil Engineer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/civil-engineer-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Civil-Engineer-jobs.html"}]},
        {"title": "Electrical Engineer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/electrical-engineer-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Electrical-Engineer-jobs.html"}]},
        {"title": "Electronics Engineer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/electronics-engineer-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Electronics-Engineer-jobs.html"}]},
        {"title": "Software/Computer Engineer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/computer-engineer-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Software-Engineer-jobs.html"}]},
        {"title": "Chemical Engineer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/chemical-engineer-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Chemical-Engineer-jobs.html"}]},
        {"title": "Industrial Engineer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/industrial-engineer-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Industrial-Engineer-jobs.html"}]},
        {"title": "Aerospace Engineer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/aerospace-engineer-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Aerospace-Engineer-jobs.html"}]},
        {"title": "Automotive Engineer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/automotive-engineer-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Automotive-Engineer-jobs.html"}]},
        {"title": "Environmental Engineer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/environmental-engineer-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Environmental-Engineer-jobs.html"}]},
        {"title": "Structural Engineer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/structural-engineer-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Structural-Engineer-jobs.html"}]},
        {"title": "Project Engineer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/project-engineer-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Project-Engineer-jobs.html"}]},
        {"title": "Petroleum Engineer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/petroleum-engineer-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Petroleum-Engineer-jobs.html"}]},
        {"title": "Mining Engineer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/mining-engineer-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Mining-Engineer-jobs.html"}]},
        {"title": "Robotics Engineer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/robotics-engineer-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Robotics-Engineer-jobs.html"}]},
        {"title": "Nuclear Engineer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/nuclear-engineer-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Nuclear-Engineer-jobs.html"}]},
        {"title": "Marine Engineer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/marine-engineer-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Marine-Engineer-jobs.html"}]},
        {"title": "Biomedical Engineer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/biomedical-engineer-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Biomedical-Engineer-jobs.html"}]},
        {"title": "QA / Test Engineer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/qa-engineer-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-QA-Engineer-jobs.html"}]},
        {"title": "Industrial Automation Engineer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/automation-engineer-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Automation-Engineer-jobs.html"}]}
    ],              
    "Healthcare": [
        {"title": "Doctor", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/doctor-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Doctor-jobs.html"}]},
        {"title": "Nurse", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/nurse-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Nurse-jobs.html"}]},
        {"title": "Pharmacist", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/pharmacist-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Pharmacist-jobs.html"}]},
        {"title": "Lab Technician", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/lab-technician-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Lab-Technician-jobs.html"}]},
        {"title": "Medical Researcher", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/medical-researcher-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Medical-Researcher-jobs.html"}]},
        {"title": "Physiotherapist", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/physiotherapist-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Physiotherapist-jobs.html"}]},
        {"title": "Radiologist", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/radiologist-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Radiologist-jobs.html"}]},
        {"title": "Surgeon", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/surgeon-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Surgeon-jobs.html"}]},
        {"title": "Healthcare Administrator", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/healthcare-administrator-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Healthcare-Administrator-jobs.html"}]},
        {"title": "Nurse Practitioner", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/nurse-practitioner-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Nurse-Practitioner-jobs.html"}]},
        {"title": "Medical Assistant", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/medical-assistant-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Medical-Assistant-jobs.html"}]},
        {"title": "Clinical Research Coordinator", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/clinical-research-coordinator-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Clinical-Research-Coordinator-jobs.html"}]},
        {"title": "Dietitian", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/dietitian-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Dietitian-jobs.html"}]},
        {"title": "Occupational Therapist", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/occupational-therapist-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Occupational-Therapist-jobs.html"}]},
        {"title": "Paramedic", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/paramedic-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Paramedic-jobs.html"}]},
        {"title": "Medical Coder", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/medical-coder-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Medical-Coder-jobs.html"}]},
        {"title": "Anesthesiologist", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/anesthesiologist-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Anesthesiologist-jobs.html"}]},
        {"title": "Medical Lab Scientist", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/medical-lab-scientist-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Medical-Lab-Scientist-jobs.html"}]},
        {"title": "Phlebotomist", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/phlebotomist-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Phlebotomist-jobs.html"}]},
        {"title": "Healthcare IT Specialist", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/healthcare-it-specialist-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Healthcare-IT-Specialist-jobs.html"}]}
    ],
    "Business & Finance": [
        {"title": "Accountant", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/accountant-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Accountant-jobs.html"}]},
        {"title": "Financial Analyst", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/financial-analyst-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Financial-Analyst-jobs.html"}]},
        {"title": "Auditor", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/auditor-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Auditor-jobs.html"}]},
        {"title": "Business Analyst", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/business-analyst-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Business-Analyst-jobs.html"}]},
        {"title": "Investment Banker", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/investment-banker-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Investment-Banker-jobs.html"}]},
        {"title": "Tax Consultant", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/tax-consultant-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Tax-Consultant-jobs.html"}]},
        {"title": "Credit Analyst", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/credit-analyst-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Credit-Analyst-jobs.html"}]},
        {"title": "Risk Manager", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/risk-manager-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Risk-Manager-jobs.html"}]},
        {"title": "Portfolio Manager", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/portfolio-manager-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Portfolio-Manager-jobs.html"}]},
        {"title": "Financial Planner", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/financial-planner-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Financial-Planner-jobs.html"}]},
        {"title": "Investment Analyst", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/investment-analyst-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Investment-Analyst-jobs.html"}]},
        {"title": "Corporate Finance Manager", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/corporate-finance-manager-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Corporate-Finance-Manager-jobs.html"}]},
        {"title": "Management Consultant", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/management-consultant-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Management-Consultant-jobs.html"}]},
        {"title": "Bank Manager", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/bank-manager-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Bank-Manager-jobs.html"}]},
        {"title": "Loan Officer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/loan-officer-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Loan-Officer-jobs.html"}]},
        {"title": "Operations Manager", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/operations-manager-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Operations-Manager-jobs.html"}]},
        {"title": "Treasury Analyst", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/treasury-analyst-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Treasury-Analyst-jobs.html"}]}
    ],
    "Education": [
        {"title": "Teacher", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/teacher-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Teacher-jobs.html"}]},
        {"title": "Professor", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/professor-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Professor-jobs.html"}]},
        {"title": "Tutor", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/tutor-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Tutor-jobs.html"}]},
        {"title": "Academic Advisor", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/academic-advisor-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Academic-Advisor-jobs.html"}]},
        {"title": "School Principal", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/school-principal-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-School-Principal-jobs.html"}]},
        {"title": "Curriculum Developer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/curriculum-developer-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Curriculum-Developer-jobs.html"}]},
        {"title": "Instructional Designer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/instructional-designer-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Instructional-Designer-jobs.html"}]},
        {"title": "Education Coordinator", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/education-coordinator-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Education-Coordinator-jobs.html"}]},
        {"title": "Special Education Teacher", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/special-education-teacher-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Special-Education-Teacher-jobs.html"}]},
        {"title": "Library Assistant", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/library-assistant-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Library-Assistant-jobs.html"}]},
        {"title": "Researcher", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/researcher-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Researcher-jobs.html"}]},
        {"title": "Lecturer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/lecturer-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Lecturer-jobs.html"}]},
        {"title": "Teacher Assistant", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/teacher-assistant-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Teacher-Assistant-jobs.html"}]},
        {"title": "Online Instructor", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/online-instructor-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Online-Instructor-jobs.html"}]},
        {"title": "Education Consultant", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/education-consultant-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Education-Consultant-jobs.html"}]},
        {"title": "Trainer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/trainer-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Trainer-jobs.html"}]},
        {"title": "Instructional Coach", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/instructional-coach-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Instructional-Coach-jobs.html"}]},
        {"title": "Education Program Manager", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/education-program-manager-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Education-Program-Manager-jobs.html"}]},
        {"title": "Tutor Coordinator", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/tutor-coordinator-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Tutor-Coordinator-jobs.html"}]},
        {"title": "Education Research Analyst", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/education-research-analyst-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Education-Research-Analyst-jobs.html"}]}
    ],
    "Arts & Design": [
    {"title": "Graphic Designer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/graphic-designer-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Graphic-Designer-jobs.html"}]},
    {"title": "UI/UX Designer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/ui-ux-designer-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-UI-UX-Designer-jobs.html"}]},
    {"title": "Interior Designer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/interior-designer-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Interior-Designer-jobs.html"}]},
    {"title": "Animator", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/animator-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Animator-jobs.html"}]},
    {"title": "Fashion Designer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/fashion-designer-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Fashion-Designer-jobs.html"}]},
    {"title": "Illustrator", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/illustrator-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Illustrator-jobs.html"}]},
    {"title": "Photographer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/photographer-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Photographer-jobs.html"}]},
    {"title": "Art Director", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/art-director-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Art-Director-jobs.html"}]},
    {"title": "Video Editor", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/video-editor-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Video-Editor-jobs.html"}]},
    {"title": "Multimedia Designer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/multimedia-designer-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Multimedia-Designer-jobs.html"}]},
    {"title": "Creative Director", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/creative-director-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Creative-Director-jobs.html"}]},
    {"title": "Web Designer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/web-designer-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Web-Designer-jobs.html"}]},
    {"title": "Set Designer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/set-designer-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Set-Designer-jobs.html"}]},
    {"title": "Fashion Stylist", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/fashion-stylist-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Fashion-Stylist-jobs.html"}]},
    {"title": "Exhibition Designer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/exhibition-designer-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Exhibition-Designer-jobs.html"}]},
    {"title": "Industrial Designer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/industrial-designer-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Industrial-Designer-jobs.html"}]},
    {"title": "Concept Artist", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/concept-artist-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Concept-Artist-jobs.html"}]},
    {"title": "Visual Designer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/visual-designer-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Visual-Designer-jobs.html"}]},
    {"title": "Stage Designer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/stage-designer-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Stage-Designer-jobs.html"}]},
    {"title": "Product Designer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/product-designer-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Product-Designer-jobs.html"}]}
    ],
    "Hospitality": [
    {"title": "Hotel Manager", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/hotel-manager-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Hotel-Manager-jobs.html"}]},
    {"title": "Restaurant Manager", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/restaurant-manager-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Restaurant-Manager-jobs.html"}]},
    {"title": "Chef", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/chef-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Chef-jobs.html"}]},
    {"title": "Front Desk Officer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/front-desk-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Front-Desk-jobs.html"}]},
    {"title": "Housekeeping Manager", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/housekeeping-manager-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Housekeeping-Manager-jobs.html"}]},
    {"title": "Concierge", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/concierge-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Concierge-jobs.html"}]},
    {"title": "Event Manager", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/event-manager-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Event-Manager-jobs.html"}]},
    {"title": "Tour Guide", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/tour-guide-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Tour-Guide-jobs.html"}]},
    {"title": "Banquet Manager", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/banquet-manager-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Banquet-Manager-jobs.html"}]},
    {"title": "Restaurant Supervisor", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/restaurant-supervisor-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Restaurant-Supervisor-jobs.html"}]},
    {"title": "Bartender", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/bartender-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Bartender-jobs.html"}]},
    {"title": "Sommelier", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/sommelier-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Sommelier-jobs.html"}]},
    {"title": "Food & Beverage Manager", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/food-beverage-manager-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Food-Beverage-Manager-jobs.html"}]},
    {"title": "Receptionist", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/receptionist-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Receptionist-jobs.html"}]},
    {"title": "Housekeeping Staff", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/housekeeping-staff-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Housekeeping-Staff-jobs.html"}]},
    {"title": "Hotel Coordinator", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/hotel-coordinator-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Hotel-Coordinator-jobs.html"}]},
    {"title": "Travel Consultant", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/travel-consultant-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Travel-Consultant-jobs.html"}]},
    {"title": "Cruise Staff", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/cruise-staff-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Cruise-Staff-jobs.html"}]},
    {"title": "Catering Manager", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/catering-manager-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Catering-Manager-jobs.html"}]},
    {"title": "Hotel Sales Manager", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/hotel-sales-manager-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Hotel-Sales-Manager-jobs.html"}]}
    ],
    "Government": [
        {"title": "Administrative Officer", "links": [{"name": "USAJobs", "url": "https://www.usajobs.gov/Search/Results?k=Administrative%20Officer"}, {"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/administrative-officer-jobs/"}]},
        {"title": "Policy Analyst", "links": [{"name": "USAJobs", "url": "https://www.usajobs.gov/Search/Results?k=Policy%20Analyst"}, {"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/policy-analyst-jobs/"}]},
        {"title": "Public Relations Officer", "links": [{"name": "USAJobs", "url": "https://www.usajobs.gov/Search/Results?k=Public%20Relations%20Officer"}, {"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/public-relations-officer-jobs/"}]},
        {"title": "Civil Engineer (Government)", "links": [{"name": "USAJobs", "url": "https://www.usajobs.gov/Search/Results?k=Civil%20Engineer"}, {"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/civil-engineer-jobs/"}]},
        {"title": "Data Analyst (Government)", "links": [{"name": "USAJobs", "url": "https://www.usajobs.gov/Search/Results?k=Data%20Analyst"}, {"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/data-analyst-jobs/"}]},
        {"title": "Health Inspector", "links": [{"name": "USAJobs", "url": "https://www.usajobs.gov/Search/Results?k=Health%20Inspector"}, {"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/health-inspector-jobs/"}]},
        {"title": "Social Worker (Government)", "links": [{"name": "USAJobs", "url": "https://www.usajobs.gov/Search/Results?k=Social%20Worker"}, {"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/social-worker-jobs/"}]},
        {"title": "Urban Planner", "links": [{"name": "USAJobs", "url": "https://www.usajobs.gov/Search/Results?k=Urban%20Planner"}, {"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/urban-planner-jobs/"}]},
        {"title": "Foreign Service Officer", "links": [{"name": "USAJobs", "url": "https://www.usajobs.gov/Search/Results?k=Foreign%20Service%20Officer"}, {"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/foreign-service-officer-jobs/"}]},
        {"title": "Government Auditor", "links": [{"name": "USAJobs", "url": "https://www.usajobs.gov/Search/Results?k=Auditor"}, {"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/auditor-jobs/"}]},
        {"title": "Law Enforcement Officer", "links": [{"name": "USAJobs", "url": "https://www.usajobs.gov/Search/Results?k=Law%20Enforcement"}, {"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/law-enforcement-officer-jobs/"}]},
        {"title": "Intelligence Analyst", "links": [{"name": "USAJobs", "url": "https://www.usajobs.gov/Search/Results?k=Intelligence%20Analyst"}, {"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/intelligence-analyst-jobs/"}]},
        {"title": "Public Health Administrator", "links": [{"name": "USAJobs", "url": "https://www.usajobs.gov/Search/Results?k=Public%20Health%20Administrator"}, {"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/public-health-administrator-jobs/"}]},
        {"title": "Tax Examiner", "links": [{"name": "USAJobs", "url": "https://www.usajobs.gov/Search/Results?k=Tax%20Examiner"}, {"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/tax-examiner-jobs/"}]},
        {"title": "Diplomat", "links": [{"name": "USAJobs", "url": "https://www.usajobs.gov/Search/Results?k=Diplomat"}, {"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/diplomat-jobs/"}]},
        {"title": "Customs Officer", "links": [{"name": "USAJobs", "url": "https://www.usajobs.gov/Search/Results?k=Customs%20Officer"}, {"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/customs-officer-jobs/"}]},
        {"title": "Environmental Specialist", "links": [{"name": "USAJobs", "url": "https://www.usajobs.gov/Search/Results?k=Environmental%20Specialist"}, {"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/environmental-specialist-jobs/"}]},
        {"title": "Transportation Planner", "links": [{"name": "USAJobs", "url": "https://www.usajobs.gov/Search/Results?k=Transportation%20Planner"}, {"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/transportation-planner-jobs/"}]},
        {"title": "Government IT Specialist", "links": [{"name": "USAJobs", "url": "https://www.usajobs.gov/Search/Results?k=IT%20Specialist"}, {"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/it-specialist-jobs/"}]},
        {"title": "Program Analyst", "links": [{"name": "USAJobs", "url": "https://www.usajobs.gov/Search/Results?k=Program%20Analyst"}, {"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/program-analyst-jobs/"}]}
    ],
    "Law": [
        {"title": "Lawyer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/lawyer-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Lawyer-jobs.html"}]},
        {"title": "Paralegal", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/paralegal-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Paralegal-jobs.html"}]},
        {"title": "Legal Assistant", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/legal-assistant-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Legal-Assistant-jobs.html"}]},
        {"title": "Corporate Lawyer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/corporate-lawyer-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Corporate-Lawyer-jobs.html"}]},
        {"title": "Criminal Lawyer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/criminal-lawyer-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Criminal-Lawyer-jobs.html"}]},
        {"title": "Legal Consultant", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/legal-consultant-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Legal-Consultant-jobs.html"}]},
        {"title": "Judge", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/judge-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Judge-jobs.html"}]},
        {"title": "Legal Researcher", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/legal-researcher-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Legal-Researcher-jobs.html"}]},
        {"title": "Immigration Lawyer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/immigration-lawyer-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Immigration-Lawyer-jobs.html"}]},
        {"title": "Contract Specialist", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/contract-specialist-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Contract-Specialist-jobs.html"}]},
        {"title": "Legal Advisor", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/legal-advisor-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Legal-Advisor-jobs.html"}]},
        {"title": "Tax Lawyer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/tax-lawyer-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Tax-Lawyer-jobs.html"}]},
        {"title": "Intellectual Property Lawyer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/intellectual-property-lawyer-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Intellectual-Property-Lawyer-jobs.html"}]},
        {"title": "Corporate Counsel", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/corporate-counsel-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Corporate-Counsel-jobs.html"}]},
        {"title": "Legal Officer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/legal-officer-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Legal-Officer-jobs.html"}]},
        {"title": "Public Prosecutor", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/public-prosecutor-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Public-Prosecutor-jobs.html"}]},
        {"title": "Legal Clerk", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/legal-clerk-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Legal-Clerk-jobs.html"}]},
        {"title": "Litigation Lawyer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/litigation-lawyer-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Litigation-Lawyer-jobs.html"}]},
        {"title": "Environmental Lawyer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/environmental-lawyer-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Environmental-Lawyer-jobs.html"}]},
        {"title": "Legal Investigator", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/legal-investigator-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Legal-Investigator-jobs.html"}]}

    ],
    "Sales & Marketing": [
        {"title": "Sales Manager", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/sales-manager-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Sales-Manager-jobs.html"}]},
        {"title": "Marketing Manager", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/marketing-manager-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Marketing-Manager-jobs.html"}]},
        {"title": "Digital Marketing Specialist", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/digital-marketing-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Digital-Marketing-jobs.html"}]},
        {"title": "Content Strategist", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/content-strategist-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Content-Strategist-jobs.html"}]},
        {"title": "SEO Specialist", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/seo-specialist-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-SEO-Specialist-jobs.html"}]},
        {"title": "Brand Manager", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/brand-manager-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Brand-Manager-jobs.html"}]},
        {"title": "Account Executive", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/account-executive-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Account-Executive-jobs.html"}]},
        {"title": "Market Research Analyst", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/market-research-analyst-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Market-Research-Analyst-jobs.html"}]},
        {"title": "Sales Representative", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/sales-representative-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Sales-Representative-jobs.html"}]},
        {"title": "Social Media Manager", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/social-media-manager-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Social-Media-Manager-jobs.html"}]},
        {"title": "Advertising Manager", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/advertising-manager-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Advertising-Manager-jobs.html"}]},
        {"title": "PR Specialist", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/public-relations-specialist-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Public-Relations-Specialist-jobs.html"}]},
        {"title": "Sales Consultant", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/sales-consultant-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Sales-Consultant-jobs.html"}]},
        {"title": "Product Marketing Manager", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/product-marketing-manager-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Product-Marketing-Manager-jobs.html"}]},
        {"title": "Business Development Manager", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/business-development-manager-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Business-Development-Manager-jobs.html"}]},
        {"title": "Key Account Manager", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/key-account-manager-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Key-Account-Manager-jobs.html"}]},
        {"title": "E-commerce Specialist", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/ecommerce-specialist-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Ecommerce-Specialist-jobs.html"}]},
        {"title": "Sales Coordinator", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/sales-coordinator-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Sales-Coordinator-jobs.html"}]},
        {"title": "Marketing Analyst", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/marketing-analyst-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Marketing-Analyst-jobs.html"}]},
        {"title": "Digital Content Creator", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/digital-content-creator-jobs/"}, {"name": "Indeed", "url": "https://www.indeed.com/q-Digital-Content-Creator-jobs.html"}]}
    ],
        "Others": [
        {"title": "Guitar Instructor", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/guitar-instructor-jobs/"},
                                                 {"name": "Indeed", "url": "https://www.indeed.com/q-Guitar-Instructor-jobs.html"}]},
        {"title": "Martial Arts Trainer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/martial-arts-trainer-jobs/"},
                                                    {"name": "Indeed", "url": "https://www.indeed.com/q-Martial-Arts-Trainer-jobs.html"}]},
        {"title": "Painting Instructor", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/painting-instructor-jobs/"},
                                                    {"name": "Indeed", "url": "https://www.indeed.com/q-Painting-Instructor-jobs.html"}]},
        {"title": "Yoga Instructor", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/yoga-instructor-jobs/"},
                                               {"name": "Indeed", "url": "https://www.indeed.com/q-Yoga-Instructor-jobs.html"}]},
        {"title": "Event Photographer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/event-photographer-jobs/"},
                                                  {"name": "Indeed", "url": "https://www.indeed.com/q-Event-Photographer-jobs.html"}]},
        {"title": "Freelance Content Writer", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/freelance-content-writer-jobs/"},
                                                        {"name": "Indeed", "url": "https://www.indeed.com/q-Freelance-Content-Writer-jobs.html"}]},
        {"title": "Music Teacher", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/music-teacher-jobs/"},
                                             {"name": "Indeed", "url": "https://www.indeed.com/q-Music-Teacher-jobs.html"}]},
        {"title": "Dance Instructor", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/dance-instructor-jobs/"},
                                                {"name": "Indeed", "url": "https://www.indeed.com/q-Dance-Instructor-jobs.html"}]},
        {"title": "Art Therapist", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/art-therapist-jobs/"},
                                             {"name": "Indeed", "url": "https://www.indeed.com/q-Art-Therapist-jobs.html"}]},
        {"title": "Photography Assistant", "links": [{"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/photography-assistant-jobs/"},
                                                     {"name": "Indeed", "url": "https://www.indeed.com/q-Photography-Assistant-jobs.html"}]}
    ]
}
# ----------------------------------------------------------

# Routes
@app.route("/")
def index():
    return redirect(url_for('login'))

def send_email(to_email, otp):
    print("[EMAIL DEBUG] send_email function called!")
    
    # Force reload environment variables
    from dotenv import load_dotenv
    import os
    env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.env')
    load_dotenv(env_path, override=True)
    
    # Get fresh values
    sender_email = os.getenv('SENDER_EMAIL', 'jobfindyou5@gmail.com')
    app_password = os.getenv('EMAIL_APP_PASSWORD', '')
    
    print(f"[DEBUG] Sender Email: {sender_email}")
    print(f"[DEBUG] Email Password: {'*' * len(app_password) if app_password else 'EMPTY'}")
    print(f"[DEBUG] Password chars: {[c for c in app_password]}")
    
    if not app_password:
        logger.warning("Email app password not configured - email will not be sent")
        print(f"[EMAIL ERROR] App password not set!")
        return False
    
    try:
        msg = MIMEText(f"Your OTP is: {otp}")
        msg['Subject'] = "JobPlatform OTP Verification"
        msg['From'] = sender_email
        msg['To'] = to_email

        print(f"[EMAIL] Attempting to send OTP to {to_email}...")
        
        # Try port 587 with TLS first (more reliable)
        try:
            with smtplib.SMTP("smtp.gmail.com", 587) as server:
                print("[EMAIL] Connecting to SMTP server on port 587...")
                server.starttls()
                print("[EMAIL] TLS started, logging in...")
                server.login(sender_email, app_password)
                print("[EMAIL] Login successful, sending message...")
                server.send_message(msg)
            print(f"[EMAIL SENT] OTP sent successfully to {to_email}")
            return True
        except Exception as e:
            print(f"[EMAIL] Port 587 failed, trying port 465: {str(e)}")
            # Fallback to port 465 (SSL)
            with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
                print("[EMAIL] Connecting to SMTP server on port 465...")
                server.login(sender_email, app_password)
                print("[EMAIL] Login successful, sending message...")
                server.send_message(msg)
            print(f"[EMAIL SENT] OTP sent successfully to {to_email}")
            return True
    except smtplib.SMTPAuthenticationError as e:
        logger.error(f"SMTP Authentication Error: {str(e)}")
        print(f"[EMAIL ERROR] Authentication failed! Error: {str(e)}")
        print("[EMAIL ERROR] Possible causes:")
        print("  1. App Password is incorrect or revoked")
        print("  2. 2-Step Verification is not enabled on the Gmail account")
        print("  3. Google blocked the sign-in attempt")
        return False
    except smtplib.SMTPException as e:
        logger.error(f"SMTP Error: {str(e)}")
        print(f"[EMAIL ERROR] SMTP Error: {str(e)}")
        return False
    except Exception as e:
        logger.error(f"Failed to send email: {str(e)}")
        print(f"[EMAIL ERROR] Failed to send email: {str(e)}")
        return False

def valid_password(password):
    """
    Server-side password validation.
    Must have at least 8 chars, one uppercase, one lowercase, one number, one special char.
    """
    pattern = r'^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?#^&])[A-Za-z\d@$!%*?#^&]{8,}$'
    return re.match(pattern, password)

def is_profile_complete(user):
    """
    Checks if the user has completed their profile.

    A profile is considered complete if the following fields are filled:
    - name
    - email
    - education (optional, add if required)
    - other mandatory fields you define

    Returns True if all required fields are filled, else False.
    """
    required_fields = ['name', 'email']  # Add more field names as needed

    for field in required_fields:
        value = getattr(user, field, None)
        if not value or value.strip() == "":
            return False

    return True

@app.route("/login", methods=["GET", "POST"])
def login():
    login_failed = False  # default

    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        user = User.query.filter_by(username=username).first()
        if user:
            if check_password_hash(user.password, password):
                login_user(user)
                # clear any leftover forgot_username from previous attempts
                session.pop("forgot_username", None)
                return redirect(url_for("select"))
            else:
                flash("Incorrect password", "danger")
                login_failed = True
                session["forgot_username"] = username  # store for forgot password
        else:
            # New user creation (first-time login) - validate password first
            if not valid_password(password):
                flash("Password must be at least 8 characters with uppercase, lowercase, number, and special character (@$!%*?#^&)", "danger")
                login_failed = True
                session["forgot_username"] = username
            else:
                new_user = User(
                    username=username,
                    password=generate_password_hash(password, method="pbkdf2:sha256"),
                    email=None
                )
                db.session.add(new_user)
                db.session.commit()
                login_user(new_user)
                # clear any leftover forgot_username from previous attempts
                session.pop("forgot_username", None)
                return redirect(url_for("select"))

    return render_template(
        "login.html",
        user=current_user if current_user.is_authenticated else None,
        login_failed=login_failed
    )


@app.route("/select", methods=["GET", "POST"])
@login_required
def select():
    if request.method == "POST":
        # ✅ Handle both JSON (from fetch) and normal form submissions
        if request.is_json:
            data = request.get_json()
            education = data.get("education")
            area = data.get("area")
        else:
            education = request.form.get("education")
            area = request.form.get("area")

        # ✅ Only update if both values exist
        if education and area:
            current_user.education = education
            current_user.area = area
            db.session.commit()
            return jsonify({"status": "success"}), 200
        else:
            return jsonify({"status": "error", "message": "Missing data"}), 400

    return render_template("select.html")


@app.route("/profile")
@login_required
def profile():
    user = current_user

    # If user has never filled profile, redirect to edit form
    if not user.full_name and not user.phone and not user.address and not user.skills and not user.photo:
        return redirect(url_for("edit_profile"))

    # Pass session overrides for education/area from select.html
    return render_template(
        "profile_summary.html",
        user=user,
        user_education=session.get("user_education", user.education),
        selected_field=session.get("selected_field", user.area)
    )

@app.route("/profile/edit", methods=["GET", "POST"])
@login_required
def edit_profile():
    user = current_user  # logged in user
    
    # Prefill from DB + session (education/area)
    if request.method == "GET":
        return render_template("profile.html", user=user, 
                               prefill={
                                   "education": session.get('user_education', user.education),
                                   "area": session.get('selected_field', user.area)
                               })
    
    # POST -> update profile
    if request.method == "POST":
        user.full_name = request.form.get("full_name")
        raw_email = (request.form.get("email") or "").strip()
        if raw_email:
            # check if already taken by another user
            existing = User.query.filter(User.email == raw_email, User.id != user.id).first()
            if existing:
                flash("That email is already in use by another account.", "danger")
                return redirect(url_for("edit_profile"))
            user.email = raw_email
        else:
            user.email = None
        user.phone = request.form.get("phone")
        user.address = request.form.get("address")
        user.skills = request.form.get("skills")
        user.education = request.form.get("education") or session.get("user_education")
        user.area = request.form.get("area") or session.get("selected_field")

        photo = request.files.get("photo")
        if photo and photo.filename != "":
            filename = secure_filename(photo.filename)
            filepath = os.path.join(app.config["UPLOAD_FOLDER"], filename)
            photo.save(filepath)
            user.photo = filename  # save file name in DB

        db.session.commit()
        return redirect(url_for("profile"))  # go to summary after save

from models import Post

@app.route("/share", methods=["POST"])
@login_required
def share():
    status_text = request.form.get("status")
    shared_image = request.files.get("shared_image")
    filename = None
    if shared_image and shared_image.filename != "":
        filename = secure_filename(shared_image.filename)
        shared_image.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))

    new_post = Post(
        user_id=current_user.id,
        content=status_text,
        image=filename
    )
    db.session.add(new_post)
    db.session.commit()

    return jsonify({'success': True, 'post_id': new_post.id})



@app.route("/profile-summary")
@login_required
def profile_summary():
    user = current_user
    return render_template("profile-summary.html", user=user)


@app.route('/save_selection', methods=['POST'])
@login_required
def save_selection():
    data = request.get_json()
    if not data:
        return jsonify({"status": "error", "message": "No data received"})

    education = data.get('education', '')
    area = data.get('area', '')

    # Save to session
    session['user_education'] = education
    session['selected_field'] = area

    # ✅ Also save to database so jobs & videos show correctly
    current_user.education = education
    current_user.area = area
    db.session.commit()

    return jsonify({"status": "success"})


@app.route("/home")
@login_required
def home():
    user_photo = None
    if current_user.photo:
        user_photo = url_for('static', filename='uploads/' + current_user.photo)

    return render_template("home.html", user=current_user, user_photo=user_photo)


@app.route('/contact')
def contact():
    return render_template('contactus.html', active_page='contact')

@app.route('/about')
def about():
    return render_template('aboutus.html', active_page='about')

# ------------------ New Jobs Route ------------------
@app.route("/jobs")
@login_required
def jobs_home():
    # Use the saved area from DB instead of session
    field = current_user.area or "Information Technology"

    jobs_list = jobs_data.get(field, jobs_data["Information Technology"])
    return render_template("jobs.html", field_name=field, jobs=jobs_list, active_page="jobs")

# ------------------------------------------------------
@app.route('/learnings')
@login_required
def learnings():
    area = current_user.area
    if not area:
        flash("Please select an area first!", "warning")
        return redirect(url_for('select'))

    key = area.replace(" ", "_")
    videos = learnings_videos.get(key)

    if not videos:
        flash("No videos found for this category.", "warning")
        return redirect(url_for('home'))

    return render_template('learnings.html', category=area, videos=videos)

@app.route('/post', methods=['GET', 'POST'])
@login_required
def post_page():
    # ✅ Reliable profile completeness check
    def is_profile_complete(user):
        required_fields = [
            user.full_name,
            user.phone,
            user.address,
            user.skills
        ]
        return all(field and str(field).strip() for field in required_fields)

    # Ensure profile completeness
    if not is_profile_complete(current_user):
        flash("Please fill your profile to visit posts.", "warning")
        return redirect(url_for("profile"))

    if request.method == 'POST':
        content = request.form.get('content', '').strip()

        # Accept multiple files named "images" or legacy single "image"
        files = request.files.getlist('images')
        if (not files or len(files) == 0 or (len(files) == 1 and files[0].filename == '')) and request.files.get('image'):
            files = [request.files.get('image')]

        saved_files = []
        upload_dir = app.config.get('UPLOAD_FOLDER') or os.path.join(app.static_folder, 'uploads')
        os.makedirs(upload_dir, exist_ok=True)

        ALLOWED_EXT = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
        def allowed_file(filename):
            return '.' in filename and filename.rsplit('.', 1)[-1].lower() in ALLOWED_EXT

        for f in files:
            if f and getattr(f, 'filename', None):
                if allowed_file(f.filename):
                    filename = secure_filename(f.filename)
                    unique_name = f"{uuid4().hex}_{filename}"
                    save_path = os.path.join(upload_dir, unique_name)

                    # ✅ Resize image before saving (max 1080x1080)
                    img = Image.open(f)
                    img.thumbnail((1080, 1080))
                    img.save(save_path)

                    saved_files.append(unique_name)

        # Save filenames list as JSON string in Post.image
        image_field_value = json.dumps(saved_files) if saved_files else None

        new_post = Post(content=content, user_id=current_user.id, image=image_field_value)
        db.session.add(new_post)
        db.session.commit()
        return redirect(url_for('post_page'))

    # ✅ Fetch posts
    user_posts = Post.query.filter_by(user_id=current_user.id).order_by(Post.timestamp.desc()).all()
    all_posts = Post.query.order_by(Post.timestamp.desc()).all()

    # ✅ Serialize posts safely (images -> list of full URLs)
    def serialize_post(post):
        filenames = []
        if post.image:
            try:
                parsed = json.loads(post.image)
                if isinstance(parsed, list):
                    filenames = parsed
                else:
                    filenames = [str(parsed)]
            except Exception:
                filenames = [post.image]

        # build full static URLs for front-end
        images_urls = [url_for('static', filename=f'uploads/{fn}') for fn in filenames]

        liked_by_me = current_user in post.liked_by
        return {
            "id": post.id,
            "title": post.title or "",
            "content": post.content or "",
            "image": filenames[0] if filenames else "",
            "images": images_urls,
            "image_filenames": filenames,
            "user_name": getattr(post.user, "username", "Y"),
            "user_photo": getattr(post.user, "photo", ""),
            "comment_count": len(post.comments) if hasattr(post, 'comments') else 0,
            "likes": len(post.liked_by),
            "liked_by_me": liked_by_me,
            "is_mine": post.user_id == current_user.id,
            "timestamp": _time_ago(post.timestamp) if post.timestamp else ""
        }

    user_posts_serialized = [serialize_post(p) for p in user_posts]
    all_posts_serialized = [serialize_post(p) for p in all_posts]

    # ✅ Render posts page
    return render_template(
        'posts.html',
        user_posts=user_posts_serialized,
        all_posts=all_posts_serialized
    )

@app.route("/forgot_password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        email = request.form.get("email")
        username = session.get("forgot_username")

        if not username:
            flash("Start from login page.", "danger")
            return redirect(url_for("login"))

        # Find user with both username + email
        user = User.query.filter_by(username=username, email=email).first()
        if not user:
            flash("Enter correct email address for your account.", "danger")
            return render_template("forgot_password.html")

        # If matched, proceed
        otp = randint(100000, 999999)
        session['forgot_otp'] = str(otp)
        session['forgot_email'] = email
        
        # Try to send email
        email_sent = send_email(email, otp)
        
        if email_sent:
            flash(f"OTP sent to {email}. Please check your inbox.", "success")
        else:
            # Email failed - show error
            flash("Failed to send OTP email. Please try again later.", "danger")
            print("[DEBUG] Email failed - check console for error details")

        return redirect(url_for("verify_otp"))

    return render_template("forgot_password.html")


@app.route('/like_post/<int:post_id>', methods=['POST'])
@login_required
def like_post(post_id):
    post = Post.query.get_or_404(post_id)

    # --- Toggle like ---
    if current_user in post.liked_by:
        post.liked_by.remove(current_user)
        liked = False
    else:
        post.liked_by.append(current_user)
        liked = True

        # --- Create notification for post owner ---
        if post.user_id != current_user.id:  # avoid notifying yourself
            from models.notifications import Notification  # ensure import
            notif = Notification(
                user_id=post.user_id,  # recipient = post owner
                message=f"{current_user.full_name or current_user.username} liked your post.",
                link=f"/post#post-{post.id}"
            )
            db.session.add(notif)

    # --- Commit changes ---
    db.session.commit()

    # --- Return JSON to frontend ---
    return jsonify({'success': True, 'liked': liked, 'likes': len(post.liked_by)})


@app.route('/edit_post/<int:post_id>', methods=['POST'])
@login_required
def edit_post(post_id):
    post = Post.query.get_or_404(post_id)
    if post.user_id != current_user.id:
        return jsonify({'success': False, 'error': 'Unauthorized'}), 403

    content = request.form.get('content', '').strip()
    if not content:
        return jsonify({'success': False, 'error': 'Content required'}), 400
    post.content = content

    # --- Image editing ---
    # keep_images: JSON array of existing filenames the user wants to keep
    keep_raw = request.form.get('keep_images', '[]')
    try:
        keep = json.loads(keep_raw)
    except Exception:
        keep = []

    # New uploaded images
    upload_dir = app.config.get('UPLOAD_FOLDER') or os.path.join(app.static_folder, 'uploads')
    ALLOWED_EXT = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
    def allowed_file(fn): return '.' in fn and fn.rsplit('.', 1)[-1].lower() in ALLOWED_EXT

    new_files = request.files.getlist('images')
    for f in new_files:
        if f and getattr(f, 'filename', None) and allowed_file(f.filename):
            filename = secure_filename(f.filename)
            unique_name = f"{uuid4().hex}_{filename}"
            save_path = os.path.join(upload_dir, unique_name)
            img = Image.open(f)
            img.thumbnail((1080, 1080))
            img.save(save_path)
            keep.append(unique_name)

    post.image = json.dumps(keep) if keep else None
    db.session.commit()

    images_urls = [url_for('static', filename=f'uploads/{fn}') for fn in keep]
    return jsonify({'success': True, 'content': post.content, 'images': images_urls})


@app.route('/delete_post/<int:post_id>', methods=['POST'])
@login_required
def delete_post(post_id):
    post = Post.query.get_or_404(post_id)
    if post.user_id != current_user.id:
        return jsonify({'success': False, 'error': 'Unauthorized'}), 403
    db.session.delete(post)
    db.session.commit()
    return jsonify({'success': True})


from models import Comment  # your Comment model

# ------------------- COMMENT ROUTE -------------------
@app.route('/comment_post/<int:post_id>', methods=['POST'])
@login_required
def comment_post(post_id):
    post = Post.query.get_or_404(post_id)
    content = request.form.get('content', '').strip()
    
    if not content:
        return jsonify({'success': False, 'error': 'Empty comment'}), 400

    comment = Comment(user_id=current_user.id, post_id=post.id, content=content)
    db.session.add(comment)

    if post.user_id != current_user.id:
        notif = Notification(
            user_id=post.user_id,
            message=f"{current_user.full_name or current_user.username} commented on your post.",
            link=f"/post#post-{post.id}"
        )
        db.session.add(notif)

    db.session.commit()
    
    return jsonify({
        'success': True,
        'comment': {
            'id': comment.id,
            'content': comment.content,
            'user_name': current_user.full_name or current_user.username,
            'user_id': current_user.id
        }
    })


# ------------------- GET COMMENTS -------------------
@app.route('/get_comments/<int:post_id>')
@login_required
def get_comments(post_id):
    comments = Comment.query.filter_by(post_id=post_id).order_by(Comment.id.asc()).all()
    data = [{
        'id': c.id,
        'content': c.content,
        'user_name': c.user.full_name or c.user.username,
        'user_photo': c.user.photo or '',
        'user_id': c.user_id,
        'is_mine': c.user_id == current_user.id,
        'likes': len(c.liked_by),
        'liked_by_me': current_user in c.liked_by
    } for c in comments]
    return jsonify({'success': True, 'comments': data})


# ------------------- LIKE COMMENT -------------------
@app.route('/like_comment/<int:comment_id>', methods=['POST'])
@login_required
def like_comment(comment_id):
    from models.comments import Comment as Cmt
    c = Cmt.query.get_or_404(comment_id)
    if current_user in c.liked_by:
        c.liked_by.remove(current_user)
        liked = False
    else:
        c.liked_by.append(current_user)
        liked = True
    db.session.commit()
    return jsonify({'success': True, 'liked': liked, 'likes': len(c.liked_by)})


# ------------------- EDIT COMMENT -------------------
@app.route('/edit_comment/<int:comment_id>', methods=['POST'])
@login_required
def edit_comment(comment_id):
    from models.comments import Comment as Cmt
    c = Cmt.query.get_or_404(comment_id)
    if c.user_id != current_user.id:
        return jsonify({'success': False, 'error': 'Unauthorized'}), 403
    content = request.form.get('content', '').strip()
    if not content:
        return jsonify({'success': False, 'error': 'Empty content'}), 400
    c.content = content
    db.session.commit()
    return jsonify({'success': True, 'content': c.content})


# ------------------- DELETE COMMENT -------------------
@app.route('/delete_comment/<int:comment_id>', methods=['POST'])
@login_required
def delete_comment(comment_id):
    from models.comments import Comment as Cmt
    c = Cmt.query.get_or_404(comment_id)
    if c.user_id != current_user.id:
        return jsonify({'success': False, 'error': 'Unauthorized'}), 403
    db.session.delete(c)
    db.session.commit()
    return jsonify({'success': True})


def _time_ago(dt):
    diff = datetime.utcnow() - dt
    s = diff.total_seconds()
    if s < 60:
        return "just now"
    elif s < 3600:
        return f"{int(s // 60)} min ago"
    elif s < 86400:
        return f"{int(s // 3600)} hr ago"
    else:
        return f"{int(s // 86400)} days ago"


# ------------------- RECENT NOTIFICATIONS -------------------
@app.route("/notifications")
@login_required
def notifications():
    notifs = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.id.desc()).limit(15).all()
    data = [{"id": n.id, "message": n.message, "link": n.link, "time": _time_ago(n.created_at)} for n in notifs]
    return jsonify(data)


# ------------------- ALL NOTIFICATIONS -------------------
@app.route("/all_notifications")
@login_required
def all_notifications():
    notifs = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.id.desc()).all()
    data = [{"id": n.id, "message": n.message, "link": n.link, "time": _time_ago(n.created_at)} for n in notifs]
    return jsonify(data)


# ------------------- DELETE NOTIFICATION -------------------
@app.route("/delete_notification/<int:notif_id>", methods=["POST"])
@login_required
def delete_notification(notif_id):
    notif = Notification.query.get_or_404(notif_id)
    if notif.user_id != current_user.id:
        return jsonify({"success": False, "error": "Unauthorized"}), 403
    db.session.delete(notif)
    db.session.commit()
    return jsonify({"success": True})


# ------------------- NOTIFICATIONS PAGE -------------------
@app.route("/notifications_page")
@login_required
def notifications_page():
    return render_template("notifications.html")


@app.route('/logout')
@login_required
def logout():
    logout_user()  # logs out the current user
    return redirect(url_for('login'))  # redirect to login page after logout

@app.route("/verify_otp", methods=["GET", "POST"])
def verify_otp():
    if request.method == "POST":
        entered_otp = request.form.get("otp")
        if 'forgot_otp' not in session:
            flash("OTP expired. Please try again.", "danger")
            return redirect(url_for("forgot_password"))

        if str(entered_otp) == str(session['forgot_otp']):
            # OTP correct → go to reset password
            return redirect(url_for("reset_password"))
        else:
            flash("Incorrect OTP. Try again.", "danger")
            return redirect(url_for("verify_otp"))
    return render_template("verify_otp.html")

@app.route("/reset_password", methods=["GET", "POST"])
def reset_password():
    if request.method == "POST":
        password = request.form.get("password")
        confirm_password = request.form.get("confirm_password")

        # Check server-side password rules
        if not valid_password(password):
            flash("Password does not meet complexity requirements.", "danger")
            return redirect(url_for("reset_password"))

        if password != confirm_password:
            flash("Passwords do not match.", "danger")
            return redirect(url_for("reset_password"))

        email = session.get('forgot_email')
        if not email:
            flash("Session expired. Start over.", "danger")
            return redirect(url_for("forgot_password"))

        user = User.query.filter_by(email=email).first()
        if not user:
            flash("User not found.", "danger")
            return redirect(url_for("forgot_password"))

        # Update the password
        user.password = generate_password_hash(password, method="pbkdf2:sha256")
        db.session.commit()

        # Clear session OTP/email
        session.pop('forgot_otp', None)
        session.pop('forgot_email', None)

        flash("Password reset successful. Please log in.", "success")
        return redirect(url_for("login"))

    return render_template("reset_password.html")

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Error handlers
@app.errorhandler(404)
def not_found_error(error):
    return render_template('error.html', error='Page not found'), 404

@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    logger.error(f"Internal server error: {str(error)}")
    return render_template('error.html', error='Internal server error'), 500

# Initialize CSRF protection
from flask_wtf.csrf import CSRFProtect
csrf = CSRFProtect(app)

if __name__ == "__main__":
    app.run(debug=True, host='0.0.0.0', port=5000)







