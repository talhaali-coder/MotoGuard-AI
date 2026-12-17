# MotoGuard AI 🚦
### Intelligent Vehicle Safety, Violation Detection and Number Plate Recognition System

MotoGuard AI is an AI-powered traffic monitoring system designed to detect vehicles, identify potential helmet violations, recognize vehicle number plates, and analyze traffic footage using computer vision and deep learning.

The system supports both image and video analysis and provides annotated results through a web-based dashboard.

---

## 🚀 Key Features

- **Vehicle Detection:** Detects cars, motorcycles, buses, and trucks.
- **Helmet Detection:** Identifies riders, helmets, and potential no-helmet violations.
- **Number Plate Detection:** Detects vehicle number plates.
- **OCR Recognition:** Uses EasyOCR to extract text from detected number plates.
- **Image Analysis:** Upload images for automated traffic analysis.
- **Video Analysis:** Process videos and generate annotated video results.
- **Evidence Management:** Stores potential violation evidence for review.
- **Violation Review:** Supports reviewing, approving, and rejecting evidence.
- **Dashboard:** Displays traffic analysis statistics and results.
- **REST API:** Provides backend endpoints through FastAPI.

## 🛠️ Technologies Used

| Component        | Technology      |
| ---------------- | --------------- |
| Frontend         | React.js, Vite  |
| Backend          | Python, FastAPI |
| Object Detection | YOLOv8          |
| Helmet Detection | ONNX Runtime    |
| OCR              | EasyOCR         |
| Image Processing | OpenCV          |
| Deep Learning    | PyTorch         |
| Database         | SQLite          |
| API Testing      | Swagger UI      |
| Version Control  | Git and GitHub  |

## 🧠 AI Models

### 1. Vehicle Detection
Uses YOLOv8 to identify:
- Car
- Motorcycle
- Bus
- Truck

### 2. Helmet Detection
Uses a custom ONNX helmet detection model to identify:
- Rider
- Helmet
- Plate
- NoHelmet

### 3. Number Plate Detection
Uses a custom YOLO model to detect vehicle number plates.

### 4. Number Plate Recognition
EasyOCR extracts text from detected number plate regions.

## 🏗️ Project Architecture

```text
MotoGuard-AI/
│
├── backend/
│   ├── models/
│   │   ├── helmet_detector/
│   │   └── plate_detector/
│   ├── routes/
│   ├── services/
│   ├── uploads/
│   ├── results/
│   └── main.py
│
├── frontend/
│   ├── src/
│   ├── public/
│   ├── package.json
│   └── index.html
│
├── .gitignore
├── README.md
├── MotoGuard_AI_Project_Documentation.docx
└── MotoGuard_AI_Final_Presentation.pptx
```

*Note: This is a simplified overview of the main project components.*

## ⚙️ Installation and Setup

### Prerequisites
- Python 3.10 or compatible version
- Node.js and npm
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/talhaali-coder/MotoGuard-AI.git
cd MotoGuard-AI
```

### 2. Backend Setup

Open a terminal in the project directory:

```powershell
cd backend
python -m venv .venv
```

Activate the virtual environment:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
pip install -r requirements.txt
```

Start the backend:

```powershell
uvicorn main:app --reload
```

Backend URL:

`http://127.0.0.1:8000`

API documentation:

`http://127.0.0.1:8000/docs`

### 3. Frontend Setup

Open a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Frontend URL:

`http://localhost:5173`

## 📸 System Workflow

1. Open the MotoGuard AI web application.
2. Select image or video analysis.
3. Upload traffic footage.
4. The backend processes the input using the AI detection models.
5. Vehicle, helmet, and number plate detections are generated.
6. OCR attempts to extract number plate text.
7. Annotated images or videos are returned.
8. Potential violation evidence can be reviewed through Evidence Management.

## 🔗 Main API Endpoints

| Method | Endpoint                      | Purpose                       |
| ------ | ----------------------------- | ----------------------------- |
| GET    | `/docs`                       | Interactive API documentation |
| POST   | `/api/analysis/analyze/image` | Analyze an image              |
| POST   | `/api/analysis/analyze/video` | Analyze a video               |

## 📊 Project Objectives

- Improve automated traffic monitoring.
- Detect motorcycles and other vehicles.
- Identify potential helmet safety violations.
- Detect and recognize vehicle number plates.
- Process both images and videos.
- Generate visual evidence for human review.
- Demonstrate the practical application of computer vision and deep learning.

## ⚠️ Current Limitations

- Detection accuracy depends on image quality, lighting, and camera angle.
- OCR may produce incorrect or incomplete number plate text.
- Helmet violation detections should be verified by a human reviewer.
- Rider-to-vehicle and plate-to-vehicle associations may not always be accurate.
- Seatbelt detection is not currently implemented.
- Processing performance depends on available hardware; the current setup supports CPU inference.

## 🔮 Future Enhancements

- Implement seatbelt detection.
- Improve number plate recognition accuracy.
- Add real-time CCTV monitoring.
- Introduce more reliable rider tracking.
- Improve vehicle and number plate association.
- Add advanced analytics and reporting.
- Optimize inference performance.

## 📄 Project Documentation

The repository also includes:

- `MotoGuard_AI_Project_Documentation.docx` — Complete project documentation.
- `MotoGuard_AI_Final_Presentation.pptx` — Final project presentation.

## 👨‍💻 Developer

**Talha Ali**

GitHub: [talhaali-coder](https://github.com/talhaali-coder)

Project Repository: [MotoGuard-AI](https://github.com/talhaali-coder/MotoGuard-AI)

---

*MotoGuard AI — Intelligent Traffic Monitoring Through Artificial Intelligence.*