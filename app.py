import os
import zipfile
import rarfile
import py7zr
import random
import shutil
import json
import cv2
import bcrypt
import requests

from flask import session
from flask import Response

from flask import send_file

from datetime import datetime

from PIL import Image

from config import STORAGE_SERVER

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    send_from_directory,
    send_file,
    flash,
    jsonify
)

from database.db import (
    insert_dataset,
    search_datasets,
    create_user,
    get_user_by_email,
    get_user_datasets,
    get_user_dataset_counts,
    get_user_statistics,
    insert_activity,
    get_recent_activities,
    delete_dataset_record,
    rename_dataset_record,
    clear_user_activities
)

from api.storage_api import (
    get_datasets,
    upload_dataset,
    get_explorer,
    delete_dataset,
    delete_storage_item,
    get_statistics,
    rename_dataset,
    get_properties,
    get_download_url,
    rename_storage_item,
    split_dataset,
    get_split_explorer,
    start_training,
    get_training_status,
    get_models
)

IMAGE_EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".bmp",
    ".gif",
    ".webp"
}

VIDEO_EXTENSIONS = {
    ".mp4",
    ".avi",
    ".mov",
    ".mkv",
    ".wmv"
}

AUDIO_EXTENSIONS = {
    ".mp3",
    ".wav",
    ".aac",
    ".flac",
    ".ogg"
}

TEXT_EXTENSIONS = {
    ".txt",
    ".csv",
    ".json",
    ".xml",
    ".md",
    ".pdf"
}

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(__name__)

app.secret_key = "your-secret-key"
app.secret_key = "dataset_manager"

BASE_DATASET_PATH = "datasets"

SPLITS_PATH = "splits"

VIDEO_THUMBNAILS = os.path.join(
    "static",
    "video_thumbnails"
)

os.makedirs(
    VIDEO_THUMBNAILS,
    exist_ok=True
)

def format_file_size(size_bytes):

    if size_bytes < 1024:
        return f"{size_bytes:.2f} B"

    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.2f} KB"

    elif size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.2f} MB"

    else:

        return f"{size_bytes / (1024 * 1024 * 1024):.2f} GB"

def get_file_metadata(file_path):

    extension = os.path.splitext(file_path)[1].upper()

    file_size = os.path.getsize(
        file_path
    )

    formatted_size = format_file_size(
        file_size
    )

    width = "-"
    height = "-"

    try:

        with Image.open(file_path) as img:

            width, height = img.size

    except:
        pass
    
    thumbnail = None
    icon = None

    video_extensions = [
        ".mp4",
        ".avi",
        ".mov",
        ".mkv",
        ".wmv"
    ]
    
    audio_extensions = [
        ".mp3",
        ".wav",
        ".flac",
        ".aac",
        ".ogg",
        ".m4a"
    ]
    
    text_extensions = [
        ".txt",
        ".csv",
        ".json",
        ".xml",
        ".md",
        ".pdf"
    ]

    if os.path.splitext(
        file_path
    )[1].lower() in video_extensions:

        thumbnail = get_video_thumbnail(
            file_path
        )
        
    elif os.path.splitext(
        file_path
    )[1].lower() in audio_extensions:

        icon = "images/Audio Thumbnail.png"    
    
    elif os.path.splitext(
        file_path
    )[1].lower() in text_extensions:

        icon = "images/Text Thumbnail.png"
    
    return {
        "extension": extension.replace(".", ""),
        "size": formatted_size,
        "width": width,
        "height": height,
        "thumbnail": thumbnail,
        "icon": icon
    }

def get_video_thumbnail(
    video_path
):

    thumbnail_name = (
        os.path.basename(video_path)
        + ".jpg"
    )

    thumbnail_path = os.path.join(
        VIDEO_THUMBNAILS,
        thumbnail_name
    )

    if os.path.exists(
        thumbnail_path
    ):
        return (
            "video_thumbnails/"
            + thumbnail_name
        )

    video = cv2.VideoCapture(
        video_path
    )

    success, frame = video.read()

    if success:

        cv2.imwrite(
            thumbnail_path,
            frame
        )

    video.release()

    return (
        "video_thumbnails/"
        + thumbnail_name
    )

def extract_archive(file_path, target_folder):

    extension = os.path.splitext(file_path)[1].lower()

    if extension == ".zip":

        with zipfile.ZipFile(file_path, "r") as zip_ref:
            zip_ref.extractall(target_folder)

    elif extension == ".rar":

        with rarfile.RarFile(file_path) as rar_ref:
            rar_ref.extractall(target_folder)

    elif extension == ".7z":

        with py7zr.SevenZipFile(file_path, mode="r") as z:
            z.extractall(target_folder)

    else:
        return False

    return True

def get_dataset_counts():

    dataset_types = [
        "images",
        "videos",
        "texts",
        "audio"
    ]

    counts = {}

    for dtype in dataset_types:

        path = os.path.join(
            BASE_DATASET_PATH,
            dtype
        )

        if not os.path.exists(path):
            counts[dtype] = 0
            continue

        datasets = [
            item
            for item in os.listdir(path)
            if os.path.isdir(
                os.path.join(path, item)
            )
        ]

        counts[dtype] = len(datasets)

    return counts

def get_local_statistics():

    total_datasets = 0
    total_files = 0
    total_size = 0
    total_classes = 0
    
    dataset_type_counts = {}
    
    largest_datasets = []

    # Count files and storage
    for root, dirs, files in os.walk(BASE_DATASET_PATH):

        total_files += len(files)

        total_size += sum(
            os.path.getsize(
                os.path.join(root, file)
            )
            for file in files
        )

    # Count datasets and classes
    for dataset_type in [
        "images",
        "videos",
        "texts",
        "audio"
    ]:

        path = os.path.join(
            BASE_DATASET_PATH,
            dataset_type
        )

        if not os.path.exists(path):
            continue

        datasets = [
            item
            for item in os.listdir(path)
            if os.path.isdir(
                os.path.join(path, item)
            )
        ]

        total_datasets += len(datasets)
        
        dataset_type_counts[
            dataset_type
        ] = len(datasets)

        for dataset in datasets:

            dataset_path = os.path.join(
                path,
                dataset
            )
            
            dataset_size = 0

            for root, dirs, files in os.walk(
                dataset_path
            ):

                dataset_size += sum(
                    os.path.getsize(
                    os.path.join(
                        root,
                        file
                    )
                )
                for file in files
            )

            largest_datasets.append({

                "name": dataset,

                "bytes": dataset_size,

                "size": (
                    f"{dataset_size / (1024 * 1024 * 1024):.2f} GB"
                    if dataset_size >= 1024 * 1024 * 1024
                    else f"{dataset_size / (1024 * 1024):.2f} MB"
                    if dataset_size >= 1024 * 1024
                    else f"{dataset_size / 1024:.2f} KB"
                )

            })

            classes = [
                item
                for item in os.listdir(dataset_path)
                if os.path.isdir(
                    os.path.join(
                        dataset_path,
                        item
                    )
                )
            ]

            total_classes += len(classes)

    total_models = 0

    models_path = os.path.join(
        "ml",
        "models"
    )

    if os.path.exists(models_path):

        total_models = len([
            file
            for file in os.listdir(models_path)
            if file.endswith(".keras")
        ])
    
    total_splits = 0

    if os.path.exists("splits"):

        total_splits = len([
            item
            for item in os.listdir("splits")
            if os.path.isdir(
                os.path.join(
                    "splits",
                    item
                )
            )
        ])
    
    largest_datasets.sort(
        key=lambda x: x["bytes"],
        reverse=True
    )

    largest_datasets = (
        largest_datasets[:5]
    )   
    
    return {
        "datasets": total_datasets,
        "files": total_files,
        "size_mb": (
            f"{total_size / (1024 * 1024 * 1024):.2f} GB"
            if total_size >= 1024 * 1024 * 1024
            else f"{total_size / (1024 * 1024):.2f} MB"
            ),
        "classes": total_classes,
        "models": total_models,
        "splits": total_splits,
        "dataset_types": dataset_type_counts,
        "largest_datasets": largest_datasets
    }

def format_size(size_mb):

    if size_mb >= 1024:
        return f"{size_mb / 1024:.2f} GB"
    return f"{size_mb:.2f} MB"    


@app.route("/")
def home():

    if "user_id" in session:

        return redirect(
            url_for("dashboard")
        )

    return redirect(
        url_for("login")
    )


@app.route("/dashboard")
def dashboard():
    
    if "user_id" not in session:

        return redirect(
            url_for("login")
        )

    stats = get_statistics(
        session["user_id"]
    )
    stats["size_mb"] = format_file_size(
    stats["size_bytes"]
    )
    
    counts = get_user_dataset_counts(
        session["user_id"]
    )
    
    activities = get_recent_activities(
        session["user_id"]
    )

    return render_template(
        "dashboard.html",
        stats=stats,
        counts=counts,
        activities=activities
    )

@app.route("/upload", methods=["GET", "POST"])
def upload():
    
    if "user_id" not in session:

        return redirect(
            url_for("login")
        )

    if request.method == "POST":

        dataset_type = request.form["dataset_type"]

        uploaded_files = request.files.getlist("files")
        
        try:

            result = upload_dataset(
                session["user_id"],
                dataset_type,
                uploaded_files
            )

        except Exception as e:

            flash(
                f"Upload failed: {e}"
            )

            return redirect(
                url_for("upload")
            )

        insert_dataset(
            result["dataset_name"],
            result["dataset_type"],
            result["storage_path"],
            result["file_count"],
            result["size_bytes"],
            session["user_id"]
        )

        insert_activity(
            session["user_id"],
            "UPLOAD",
            f"Uploaded dataset '{result['dataset_name']}'"
        )

        flash("Dataset uploaded successfully.")

        return redirect(
            url_for("upload")
        )

    return render_template("upload.html")

@app.route("/explorer")
def explorer():
    
    if "user_id" not in session:

        return redirect(
            url_for("login")
        )   
    
    search_query = request.args.get(
        "search",
        ""
    )
    
    sort_option = request.args.get(
        "sort",
        "az"
    )
    
    folder_search = request.args.get(
        "folder_search",
            ""
    ).strip().lower()

    file_search = request.args.get(
        "file_search",
        ""
    ).strip().lower()

    storage = get_datasets(
        session["user_id"]
    )

    counts = {
        "images": len(storage.get("images", [])),
        "videos": len(storage.get("videos", [])),
        "texts": len(storage.get("texts", [])),
        "audio": len(storage.get("audio", []))
    }

    selected_type = request.args.get(
        "type",
        "images"
    )

    selected_dataset = request.args.get(
        "dataset"
    )

    selected_folder = request.args.get(
        "folder"
    )

    datasets = []
    folders = []
    files = []
    
    if search_query.strip():

        rows = search_datasets(
            search_query,
            session["user_id"]
        )

        storage_datasets = set(
            storage.get(selected_type, [])
        )

        datasets = [

            row[1]

            for row in rows

                if (
                    row[2] == selected_type
                    and row[1] in storage_datasets
                )

            ]

    else:

        datasets = storage.get(
            selected_type,
            []
        ) 
    
    if sort_option == "za":

        datasets.sort(
            reverse=True
        )

    else:

        datasets.sort()    

    dataset_path = os.path.join(
        BASE_DATASET_PATH,
        selected_type
    )
    
    # LEVEL 3
    if selected_dataset:

        explorer_data = get_explorer(
            session["user_id"],
            selected_type,
            selected_dataset
        )

        folders = explorer_data["folders"]
        files = explorer_data["files"]

        if folder_search:
            folders = [
                folder
                for folder in folders
                if folder_search in folder.lower()
            ]

    # LEVEL 4
    if selected_folder:

        explorer_data = get_explorer(
            session["user_id"],
            selected_type,
            selected_dataset,
            selected_folder
        )

        files = explorer_data["files"]

        if file_search:

            files = [
                file
                for file in files
                if file_search in file["name"].lower()
            ]    
                           
    return render_template(
        "explorer.html",
        counts=counts,
        datasets=datasets,
        folders=folders,
        files=files,
        selected_type=selected_type,
        selected_dataset=selected_dataset,
        selected_folder=selected_folder,
        STORAGE_SERVER=STORAGE_SERVER
    )

@app.route("/statistics")
def statistics():

    if "user_id" not in session:

        return redirect(
            url_for("login")
        )

    stats = get_user_statistics(
        session["user_id"]
    )

    storage_stats = get_statistics(
        session["user_id"]
    )

    stats["classes"] = storage_stats["classes"]
    stats["splits"] = storage_stats["splits"]
    stats["models"] = storage_stats["models"]
    stats["dataset_types"] = storage_stats["dataset_types"]
    stats["largest_datasets"] = storage_stats["largest_datasets"]

    counts = get_user_dataset_counts(
        session["user_id"]
    )

    return render_template(
        "statistics.html",
        stats=stats,
        counts=counts
    )

@app.route("/split", methods=["GET", "POST"])
def split():
    
    if "user_id" not in session:

        return redirect(
            url_for("login")
        )
    
    train_percent = 70
    validation_percent = 15
    test_percent = 15
    
    split_generated = False

    train_result = 0
    validation_result = 0
    test_result = 0

    if request.method == "POST":
        
        train_percent = int(request.form["train_percent"])
        validation_percent = int(request.form["validation_percent"])
        test_percent = int(request.form["test_percent"])

        dataset_type = request.form[
            "dataset_type"
        ]   

        dataset_name = request.form[
            "dataset_name"
        ]
        
        result = split_dataset(
            session["user_id"],
            dataset_type,
            dataset_name,
            train_percent,
            validation_percent,
            test_percent
        )

        split_name = result["split_name"]

        return redirect(
            url_for(
                "split",
                type=dataset_type,
                dataset=dataset_name,
                generated=1,
                split_name=split_name,
                train=train_percent,
                val=validation_percent,
                test=test_percent
            )
        )

    counts = get_user_dataset_counts(
        session["user_id"]
    )

    selected_type = request.args.get(
        "type",
        "images"
    )

    selected_dataset = request.args.get(
    "dataset"
    )
    
    generated = request.args.get(
    "generated"
    )
    
    selected_split_name = request.args.get(
    "split_name"
    )
    
    train_percent = int(
    request.args.get("train", 70)
    )

    validation_percent = int(
    request.args.get("val", 15)
    )

    test_percent = int(
    request.args.get("test", 15)
    )

    if generated:
        split_generated = True
    
    available_splits = []
    
    selected_split_folder = request.args.get(
    "split_folder"
    )
    
    split_files = []
    
    selected_class = request.args.get(
        "class_name"
    )

    split_classes = []        

    total_files = 0
    total_classes = 0

    datasets = []

    storage = get_datasets(
        session["user_id"]
    )

    datasets = storage.get(
        selected_type,
        []
    )
    
    if selected_dataset:

        explorer = get_split_explorer(
            session["user_id"],
            selected_type,
            selected_dataset,
            selected_split_name,
            selected_split_folder,
            selected_class
        ) 

        available_splits = explorer["available_splits"]
        total_files = explorer["total_files"]
        total_classes = explorer["total_classes"]
        train_result = explorer["train"]
        validation_result = explorer["validation"]
        test_result = explorer["test"]
        split_classes = explorer["split_classes"]
        split_files = explorer["split_files"] 
    
    return render_template(
        "split.html",
        counts=counts,
        datasets=datasets,
        selected_type=selected_type,
        selected_dataset=selected_dataset,
        total_files=total_files,
        total_classes=total_classes,
        split_generated=split_generated,
        train_result=train_result,
        validation_result=validation_result,
        test_result=test_result,
        selected_split_folder=selected_split_folder,
        split_files=split_files,
        split_classes=split_classes,
        selected_class=selected_class,
        train_percent=train_percent,
        val_percent=validation_percent,
        test_percent=test_percent,
        selected_split_name=selected_split_name,
        available_splits=available_splits,
        STORAGE_SERVER=STORAGE_SERVER
    )

@app.route("/training", methods=["GET", "POST"])
def training():
    
    if "user_id" not in session:

        return redirect(
            url_for("login")
        )
    
    counts = get_user_dataset_counts(
        session["user_id"]
    )
        
    datasets = []
    available_splits = []

    train_count = 0
    validation_count = 0
    test_count = 0
        
    training_supported = False

    total_files = 0
    total_classes = 0
        
    saved_models = []
    
    training_accuracy = None
    training_loss = None
    training_classes = None
    detected_classes = []
    
    if request.method == "POST":

        dataset_type = request.form[
            "dataset_type"
        ]

        dataset_name = request.form[
            "dataset_name"
        ]
            
        architecture = request.form[
            "architecture"
        ]

        epochs = int(
            request.form["epochs"]
        )

        batch_size = int(
            request.form["batch_size"]
        )

        image_size = int(
            request.form["image_size"]
        )

        learning_rate = float(
            request.form["learning_rate"]
        )
            
        split_name = request.form[
            "split_name"
        ]

        train_path = os.path.join(
            SPLITS_PATH,
            dataset_name,
            split_name,
            "train"
        )

        validation_path = os.path.join(
            SPLITS_PATH,
            dataset_name,
            split_name,
            "validation"
        )

        model_save_path = os.path.join(
            "ml",
            "models",
            f"{dataset_name}_{split_name}.keras"
        )

        start_training(
            session["user_id"],
            train_path=train_path,
            validation_path=validation_path,
            epochs=epochs,
            batch_size=batch_size,
            image_size=image_size,
            learning_rate=learning_rate,
            model_save_path=model_save_path
        )
        
        selected_type = dataset_type
        selected_dataset = dataset_name
        selected_split_name = split_name
        
        return redirect(
            url_for(
                "training",
                type=selected_type,
                dataset=selected_dataset,
                split_name=selected_split_name
            )
        )
        
    else:

        selected_type = request.args.get(
            "type",
            "images"
        )

        selected_dataset = request.args.get(
            "dataset"
        )

        selected_split_name = request.args.get(
            "split_name"
        )

    type_path = os.path.join(
        BASE_DATASET_PATH,
        selected_type
    )

    storage = get_datasets(
        session["user_id"]
    )

    datasets = storage.get(
        selected_type,
        []
    )  
    
    if selected_dataset:

        explorer = get_split_explorer(
            session["user_id"],
            selected_type,
            selected_dataset,
            selected_split_name
        )

        available_splits = explorer["available_splits"]
        total_files = explorer["total_files"]
        total_classes = explorer["total_classes"]
        train_count = explorer["train"]
        validation_count = explorer["validation"]
        test_count = explorer["test"]
        detected_classes = explorer["split_classes"]

        if (
            selected_type == "images"
            and detected_classes
        ):
            training_supported = True
            
        saved_models = get_models()
    
    if saved_models:

        latest_model = max(
            saved_models,
            key=lambda model:
            model["created"]
        )

        training_accuracy = latest_model[
            "accuracy"
        ]

        training_loss = latest_model[
            "loss"
        ]
        training_classes = latest_model[
            "classes"
        ]
                                          
    return render_template(
        "training.html",
        counts=counts,
        datasets=datasets,
        selected_type=selected_type,
        selected_dataset=selected_dataset,
        selected_split_name=selected_split_name,
        available_splits=available_splits,
        train_count=train_count,
        validation_count=validation_count,
        test_count=test_count,
        total_files=total_files,
        total_classes=total_classes,
        detected_classes=detected_classes,
        training_supported=training_supported,
        training_accuracy=training_accuracy,
        training_loss=training_loss,
        training_classes=training_classes,
        saved_models=saved_models
        )
    
@app.route("/training_status")
def training_status():

    return get_training_status()
    

@app.route("/prediction", methods=["GET", "POST"])
def prediction():
    
    if "user_id" not in session:

        return redirect(
            url_for("login")
        )

    saved_models = []
    
    prediction_results = []
    
    if request.method == "POST":
        
        model_name = request.form.get(
            "model_name"
        )
        
        if not model_name:
            return redirect(
                url_for("prediction")
            )
        
        selected_model_name = model_name
        files = request.files.getlist(
            "images"
        )
        
        response = requests.post(
            f"{STORAGE_SERVER}/predict",

            data={
                "model_name": model_name
            },

            files=[

                (

                    "images",

                    (
                        file.filename,
                        file.stream,
                        file.mimetype
                    )
                )
                for file in files
            ]
        )

        response.raise_for_status()
        prediction_results = response.json()["results"]
    
    selected_model = None

    if request.method == "GET":

        selected_model_name = request.args.get(
            "model"
        )

    saved_models = get_models()

    selected_model = None

    if request.method == "GET":

        selected_model_name = request.args.get(
            "model"
        )

    else:

        selected_model_name = model_name

    for model in saved_models:

        if (
            selected_model_name
            and model["name"] == selected_model_name
        ):

            selected_model = model
            break
    
    return render_template(
        "prediction.html",
        saved_models=saved_models,
        selected_model=selected_model,
        prediction_results=prediction_results
    )

@app.route("/dataset-file/<path:filepath>")
def dataset_file(filepath):

    response = requests.get(
        f"{STORAGE_SERVER}/dataset-file/{filepath}",
        params={
            "user_id": session["user_id"]
        },
        stream=True
    )

    return Response(
        response.iter_content(8192),
        content_type=response.headers.get("Content-Type")
    )

@app.route("/split-file/<path:filepath>")
def split_file(filepath):

    response = requests.get(
        f"{STORAGE_SERVER}/split-file/{filepath}",
        params={
            "user_id": session["user_id"]
        },
        stream=True
    )

    return Response(
        response.iter_content(8192),
        content_type=response.headers.get("Content-Type")
    )

@app.route("/delete_item")
def delete_item():
    
    if "user_id" not in session:

        return redirect(
            url_for("login")
        )

    item_path = request.args.get(
        "path"
    )

    if not item_path:
        return redirect(request.referrer)

    item_path = request.args.get("path")

    if not item_path:
        return redirect(request.referrer)

    parts = item_path.replace("\\", "/").split("/")

    delete_storage_item(
        session["user_id"],
        item_path
    )

    if len(parts) == 3:

        dataset_name = parts[2]

        delete_dataset_record(
            dataset_name,
            session["user_id"]
        ) 
    
    try:
        return redirect(request.referrer)
    except:
        return redirect(url_for("explorer"))     

@app.route("/rename_item", methods=["POST"])
def rename_item():

    old_path = request.form.get(
        "old_path"
    )

    new_name = request.form.get(
        "new_name"
    )

    if not old_path or not new_name:
        return redirect(
            request.referrer
        )

    parent_dir = os.path.dirname(
        old_path
    )

    if os.path.isfile(old_path):

        extension = os.path.splitext(
            old_path
        )[1]

        new_path = os.path.join(
            parent_dir,
            new_name + extension
        )

    else:

        new_path = os.path.join(
            parent_dir,
            new_name
        )
    
    parts = old_path.replace("\\", "/").split("/")

    # Dataset rename
    if len(parts) == 3:

        rename_dataset(
            session["user_id"],
            parts[1],
            parts[2],
            new_name
        )

    # File / Folder rename
    else:

        rename_storage_item(
            session["user_id"],
            old_path,
            new_name
        )
    
    old_name = os.path.basename(
    old_path
    )

    new_name = os.path.basename(
        new_path
    )

    if old_path.count("/") == 2 or old_path.count("\\") == 2:

        rename_dataset_record(
            old_name,
            new_name,
            new_path,
            session["user_id"]
        )

        insert_activity(
            session["user_id"],
            "RENAME",
            f"Renamed dataset '{old_name}' to '{new_name}'"
        )

    return redirect(
        request.referrer
    )    


def get_folder_size(folder_path):

    total_size = 0

    for root, dirs, files in os.walk(folder_path):

        for file in files:

            file_path = os.path.join(
                root,
                file
            )

            total_size += os.path.getsize(
                file_path
            )

    return total_size

def get_folder_stats(
    folder_path
):

    total_files = 0

    total_size = 0

    for root, dirs, files in os.walk(
        folder_path
    ):

        total_files += len(
            files
        )

        total_size += sum(
            os.path.getsize(
                os.path.join(
                    root,
                    file
                )
            )
            for file in files
        )

    return (
        total_files,
        total_size
    )
    
    
@app.route("/rename_model")
def rename_model():

    if "user_id" not in session:
        return jsonify({"success": False}), 401

    old_name = request.args.get("old_name")
    new_name = request.args.get("new_name")

    response = requests.post(

        f"{STORAGE_SERVER}/rename-model",

        json={
            "old_name": old_name,
            "new_name": new_name
        }

    )

    return jsonify(
        response.json()
    )

@app.route("/download_model")
def download_model():

    model_name = request.args.get(
        "model_name"
    )

    return redirect(
        f"{STORAGE_SERVER}/download-model?model_name={model_name}"
    )
    
@app.route("/model_properties")
def model_properties():

    model_name = request.args.get(
        "model_name"
    )

    response = requests.get(
        f"{STORAGE_SERVER}/model-properties",
        params={
            "model_name": model_name
        }

    )

    return jsonify(
        response.json()
    )

@app.route("/download_item")
def download_item():
    
    if "user_id" not in session:

        return redirect(
            url_for("login")
        )
    
    item_path = request.args.get(
        "path"
    )
    
    if not item_path:
        return redirect(
            request.referrer
        )

    return redirect(
        get_download_url(
            session["user_id"],
            item_path
        )
    )

@app.route("/properties")
def properties():

    if "user_id" not in session:
        return redirect(url_for("login"))

    item_path = request.args.get("path")

    if not item_path:
        return jsonify({})

    # ==========================
    # LOCAL FILES (ML Models)
    # ==========================
    if item_path.startswith("ml/"):

        if not os.path.exists(item_path):
            return jsonify({"success": False}), 404

        if os.path.isdir(item_path):

            size_bytes = get_folder_size(item_path)

            files, folders = get_folder_stats(item_path)

        else:

            size_bytes = os.path.getsize(item_path)

            files = 0
            folders = 0

        data = {
            "name": os.path.basename(item_path),
            "path": item_path,
            "size": format_file_size(size_bytes),
            "is_file": os.path.isfile(item_path),
            "is_folder": os.path.isdir(item_path),
            "files": files,
            "folders": folders,
            "created": datetime.fromtimestamp(
                os.path.getctime(item_path)
            ).strftime("%d %b %Y %I:%M %p"),
            "modified": datetime.fromtimestamp(
                os.path.getmtime(item_path)
            ).strftime("%d %b %Y %I:%M %p")
        }

        return jsonify(data)

    # ==========================
    # STORAGE SERVER FILES
    # ==========================
    properties = get_properties(
        session["user_id"],
        item_path
    )

    return jsonify({
        "name": properties["name"],
        "path": properties["path"],
        "size": format_file_size(properties["size_bytes"]),
        "is_file": properties["is_file"],
        "is_folder": not properties["is_file"],
        "files": properties["files"],
        "folders": properties["folders"],
        "created": properties["created"],
        "modified": properties["modified"]
    })


def validate_dataset_type(
    dataset_path,
    selected_type
):

    extension_map = {
        "images": IMAGE_EXTENSIONS,
        "videos": VIDEO_EXTENSIONS,
        "audio": AUDIO_EXTENSIONS,
        "texts": TEXT_EXTENSIONS
    }

    allowed = extension_map.get(
        selected_type,
        set()
    )

    for root, dirs, files in os.walk(
        dataset_path
    ):

        for file in files:

            ext = os.path.splitext(
                file
            )[1].lower()

            if ext not in allowed:

                return False, file

    return True, None

@app.route(
    "/register",
    methods=["GET", "POST"]
)
def register():
    
    if "user_id" in session:

        return redirect(
            url_for("dashboard")
        )

    if request.method == "POST":

        username = request.form["username"]

        email = request.form["email"]

        password = request.form["password"]

        existing_user = get_user_by_email(
            email
        )

        if existing_user:

            flash(
                "Email already exists"
            )

            return redirect(
                url_for("register")
            )

        password_hash = bcrypt.hashpw(
            password.encode("utf-8"),
            bcrypt.gensalt()
        ).decode("utf-8")

        create_user(
            username,
            email,
            password_hash
        )

        return redirect(
            url_for("login")
        )
        
    return render_template(
        "register.html"
    )

@app.route(
    "/login",
    methods=["GET", "POST"]
)
def login():
    
    if "user_id" in session:

        return redirect(
            url_for("dashboard")
        )

    if request.method == "POST":

        email = request.form["email"]

        password = request.form["password"]

        user = get_user_by_email(
            email
        )

        if user:

            stored_hash = user[3]

            if bcrypt.checkpw(
                password.encode("utf-8"),
                stored_hash.encode("utf-8")
            ):

                session["user_id"] = user[0]

                session["username"] = user[1]

                clear_user_activities(
                    user[0]
                )

                return redirect(
                    url_for("dashboard")
                )
        flash("Invalid Email or Password")

    return render_template(
        "login.html"
    )

@app.route("/logout")
def logout():

    session.clear()

    return redirect(
        url_for("login")
    )
    
@app.route("/models")
def models():

    return get_models()    

@app.route("/delete_model")
def delete_model():

    if "user_id" not in session:
        return jsonify({"success": False}), 401

    model_name = request.args.get(
        "model_name"
    )

    response = requests.post(

        f"{STORAGE_SERVER}/delete-model",

        json={
            "model_name": model_name
        }

    )

    return jsonify(
        response.json()
    )
    
def routes():

    output = []

    for rule in app.url_map.iter_rules():
        output.append(str(rule))

    return "<br>".join(sorted(output))

if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True
    )    
