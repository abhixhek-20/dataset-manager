import requests
from config import STORAGE_SERVER


def get_datasets(user_id):

    response = requests.get(
        f"{STORAGE_SERVER}/datasets",
        params={
            "user_id": user_id
        }
    )

    response.raise_for_status()
    return response.json()

def upload_dataset(
    user_id,
    dataset_type,
    uploaded_files
):

    files = []
    for file in uploaded_files:
        files.append(
            (
                "files",
                (
                    file.filename,
                    file.stream,
                    file.mimetype
                )
            )
        )

    response = requests.post(
        f"{STORAGE_SERVER}/upload",
        data={
            "user_id": user_id,
            "dataset_type": dataset_type
        },
        files=files
    )
    response.raise_for_status()
    return response.json()

def get_explorer(
    user_id,
    dataset_type,
    dataset_name=None,
    folder_name=None
):

    response = requests.get(
        f"{STORAGE_SERVER}/explorer",
        params={
            "user_id": user_id,
            "type": dataset_type,
            "dataset": dataset_name,
            "folder": folder_name
        }
    )

    response.raise_for_status()
    return response.json()

def delete_dataset(
    user_id,
    dataset_type,
    dataset_name
):

    response = requests.post(
        f"{STORAGE_SERVER}/delete",
        json={
            "user_id": user_id,
            "dataset_type": dataset_type,
            "dataset_name": dataset_name
        }
    )

    response.raise_for_status()
    return response.json()

def delete_storage_item(
    user_id,
    path
):

    response = requests.post(
        f"{STORAGE_SERVER}/delete-item",
        json={
            "user_id": user_id,
            "path": path
        }
    )

    response.raise_for_status()
    return response.json()

def get_statistics(user_id):

    response = requests.get(
        f"{STORAGE_SERVER}/statistics",
        params={
            "user_id": user_id
        }
    )

    response.raise_for_status()
    return response.json()

def rename_dataset(
    user_id,
    dataset_type,
    old_name,
    new_name
):

    response = requests.post(
        f"{STORAGE_SERVER}/rename",
        json={
            "user_id": user_id,
            "dataset_type": dataset_type,
            "old_name": old_name,
            "new_name": new_name
        }
    )

    response.raise_for_status()
    return response.json()

def get_properties(
    user_id,
    path
):

    response = requests.get(
        f"{STORAGE_SERVER}/properties",
        params={
            "user_id": user_id,
            "path": path
        }
    )
    
    response.raise_for_status()
    return response.json()

def get_download_url(
    user_id,
    path
):

    return (
        f"{STORAGE_SERVER}/download"
        f"?user_id={user_id}"
        f"&path={path}"
    )
    
def rename_storage_item(
    user_id,
    old_path,
    new_name
):

    response = requests.post(
        f"{STORAGE_SERVER}/rename-item",
        json={
            "user_id": user_id,
            "old_path": old_path,
            "new_name": new_name
        }
    )

    response.raise_for_status()
    return response.json()

def split_dataset(
    user_id,
    dataset_type,
    dataset_name,
    train_percent,
    validation_percent,
    test_percent
):

    response = requests.post(
        f"{STORAGE_SERVER}/split",
        json={
            "user_id": user_id,
            "dataset_type": dataset_type,
            "dataset_name": dataset_name,
            "train_percent": train_percent,
            "validation_percent": validation_percent,
            "test_percent": test_percent
        }

    )

    response.raise_for_status()
    return response.json()

def get_split_explorer(
    user_id,
    dataset_type,
    dataset,
    split_name=None,
    folder=None,
    class_name=None
):
    
    response = requests.get(
        f"{STORAGE_SERVER}/split-explorer",
        params={
            "user_id": user_id,
            "type": dataset_type,
            "dataset": dataset,
            "split": split_name,
            "folder": folder,
            "class": class_name
        }
    )

    response.raise_for_status()
    return response.json()

def start_training(
    user_id,
    train_path,
    validation_path,
    epochs,
    batch_size,
    image_size,
    learning_rate,
    model_save_path
):

    response = requests.post(
        f"{STORAGE_SERVER}/train",
        json={
            "user_id": user_id,
            "train_path": train_path,
            "validation_path": validation_path,
            "epochs": epochs,
            "batch_size": batch_size,
            "image_size": image_size,
            "learning_rate": learning_rate,
            "model_save_path": model_save_path
        }
    )

    response.raise_for_status()
    return response.json()

def get_training_status():

    response = requests.get(
        f"{STORAGE_SERVER}/training-status"
    )

    response.raise_for_status()
    return response.json()

def get_models():

    response = requests.get(
        f"{STORAGE_SERVER}/models"
    )

    response.raise_for_status()
    return response.json()

def rename_model(
    old_name,
    new_name
):

    response = requests.post(

        f"{STORAGE_SERVER}/rename-model",

        json={

            "old_name": old_name,
            "new_name": new_name

        }

    )

    response.raise_for_status()

    return response.json()