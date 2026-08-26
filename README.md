# Dataset Manager

Dataset Manager is the main web application of the Dataset Management Platform. It provides a centralized interface for users to upload, organize, explore, and manage datasets while communicating with the Dataset Server for storage and machine-learning operations.

## Features

- User registration and authentication
- User-specific dataset management and activity tracking
- Support for image, video, text, and audio datasets
- Dataset upload and archive handling
- Dataset Explorer with search, sorting, and hierarchical navigation
- File and folder operations, including rename, delete, download, and properties
- Dataset statistics
- Configurable Train / Validation / Test dataset splitting
- Split exploration
- Image classification training workflow
- Training status monitoring
- Model management and image prediction

> **Note:** The current training workflow is enabled for image datasets.

## Architecture

```text
User
  |
  v
Dataset Manager
(Web Application)
  |
  | HTTP requests
  v
Dataset Server
(Storage and ML Service)
```

The application imports storage operations through `api/storage_api.py` and communicates with the Dataset Server for dataset exploration, splitting, training, model operations, and prediction.

## Technology Stack

- Python
- Flask
- Flask-SQLAlchemy
- HTML, CSS, JavaScript, and Jinja2
- TensorFlow / Keras
- NumPy
- OpenCV
- Pillow
- Requests
- Py7zr and Rarfile

See `requirements.txt` for the complete list of dependencies.

## Project Structure

```text
dataset-manager/
├── api/              # Dataset Server communication layer
├── database/         # Database operations
├── static/           # Static assets
├── templates/        # Application templates
├── app.py            # Main Flask application
├── config.py         # Application configuration
└── requirements.txt  # Python dependencies
```

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/abhixhek-20/dataset-manager.git
cd dataset-manager
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

Activate it:

**Windows**
```bash
venv\Scripts\activate
```

**Linux/macOS**
```bash
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure and start the Dataset Server

Clone and start the [Dataset Server](https://github.com/abhixhek-20/dataset-server). Ensure the storage server configuration in `config.py` points to the running server.

### 5. Run the application

```bash
python app.py
```

## Dataset Workflow

```text
Upload Dataset
      ↓
Organize and Explore
      ↓
Manage Files and Dataset Information
      ↓
Create Train / Validation / Test Split
      ↓
Train an Image Classification Model
      ↓
Monitor Training and Manage Models
      ↓
Make Predictions
```

The default split values in the application are **70% training, 15% validation, and 15% testing**, and the split percentages can be configured through the application interface.

## Related Repository

[Dataset Server](https://github.com/abhixhek-20/dataset-server) provides the storage, dataset-processing, training, and model-related services used by this application.

## Author

**Abhishek Soni**
