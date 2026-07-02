import psycopg2
import os
from api.storage_api import get_statistics

DB_HOST = "aws-1-ap-northeast-2.pooler.supabase.com"
DB_NAME = "postgres"
DB_USER = "postgres.awfzkwjddrkhnidsgmnt"
DB_PASSWORD = "abhishek@201004"
DB_PORT = "6543"

def get_connection():

    return psycopg2.connect(
        host=DB_HOST,
        database=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
        port=DB_PORT,
        sslmode="require"
    )


def insert_dataset(
    name,
    dataset_type,
    path,
    file_count,
    size_bytes,
    owner_id
):

    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO datasets
        (
            name,
            type,
            path,
            file_count,
            size_bytes,
            owner_id
        )
        VALUES
        (
            %s,
            %s,
            %s,
            %s,
            %s,
            %s
        )
        """,
        (
            name,
            dataset_type,
            path,
            file_count,
            size_bytes,
            owner_id
        )
    )

    conn.commit()
    cur.close()
    conn.close()

def create_user(
    username,
    email,
    password_hash
):

    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO users
        (
            username,
            email,
            password_hash
        )
        VALUES
        (
            %s,
            %s,
            %s
        )
        """,
        (
            username,
            email,
            password_hash
        )
    )

    conn.commit()
    cur.close()
    conn.close() 
    

def get_user_by_email(
    email
):

    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT *
        FROM users
        WHERE email = %s
        """,
        (
            email,
        )
    )

    user = cur.fetchone()
    cur.close()
    conn.close()
    return user


def get_user_datasets(
    user_id,
    dataset_type
):

    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT name
        FROM datasets
        WHERE owner_id = %s
        AND type = %s
        AND is_deleted = FALSE
        ORDER BY name
        """,
        (
            user_id,
            dataset_type
        )
    )

    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows
     
def get_datasets():

    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT *
        FROM datasets
        WHERE is_deleted = FALSE
        ORDER BY created_at DESC
        """
    )

    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows    

def search_datasets(
    query,
    user_id
):

    conn = get_connection()

    cur = conn.cursor()

    cur.execute(
        """
        SELECT *
        FROM datasets
        WHERE owner_id = %s
        AND is_deleted = FALSE
        AND name ILIKE %s
        ORDER BY created_at DESC
        """,
        (
            user_id,
            f"%{query}%"
        )
    )

    rows = cur.fetchall()

    cur.close()
    conn.close()

    return rows

def get_user_dataset_counts(user_id):

    stats = get_statistics(user_id)

    return stats["dataset_types"]

def get_user_statistics(user_id):

    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT
            COUNT(*),
            COALESCE(SUM(file_count),0),
            COALESCE(SUM(size_bytes),0)
        FROM datasets
        WHERE owner_id = %s
        """,
        (user_id,)
    )

    row = cur.fetchone()
    
    dataset_types = get_user_dataset_counts(
        user_id
    )
    
    cur.execute(
        """
        SELECT COUNT(*)
        FROM models
        WHERE owner_id = %s
        """,
        (user_id,)
    )

    models_count = cur.fetchone()[0]

    splits_count = 0
    classes_count = 0
    
    cur.execute(
        """
        SELECT
            name,
            size_bytes
        FROM datasets
        WHERE owner_id = %s
        ORDER BY size_bytes DESC
        LIMIT 5
        """,
        (user_id,)
    )
    
    largest_rows = cur.fetchall()
    largest_datasets = []

    for dataset in largest_rows:
        largest_datasets.append(
            {
                "name": dataset[0],
                "size": format_size(
                    dataset[1]
                )
            }
        )

    cur.close()
    conn.close()
    
    return {
        "datasets": row[0],
        "files": row[1],
        "size_mb": format_size(row[2]),
        "classes": classes_count,
        "models": models_count,
        "splits": splits_count,
        "largest_datasets": largest_datasets,
        "dataset_types": dataset_types
    }
    
def format_size(size_bytes):

    if size_bytes < 1024:
        return f"{size_bytes} B"

    elif size_bytes < 1024 * 1024:
        return f"{round(size_bytes / 1024, 2)} KB"

    elif size_bytes < 1024 * 1024 * 1024:
        return f"{round(size_bytes / (1024 * 1024), 2)} MB"

    else:
        return f"{round(size_bytes / (1024 * 1024 * 1024), 2)} GB"    

def insert_activity(
    owner_id,
    activity_type,
    description
):

    conn = get_connection()

    cur = conn.cursor()

    cur.execute(
        """
        INSERT INTO activities
        (
            owner_id,
            activity_type,
            description
        )
        VALUES
        (
            %s,
            %s,
            %s
        )
        """,
        (
            owner_id,
            activity_type,
            description
        )
    )

    conn.commit()

    cur.close()
    conn.close()


def get_recent_activities(
    user_id,
    limit=10
):

    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT
            activity_type,
            description,
            created_at
        FROM activities
        WHERE owner_id = %s
        ORDER BY created_at DESC
        LIMIT %s
        """,
        (
            user_id,
            limit
        )
    )

    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows

def clear_user_activities(
    user_id
):

    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        DELETE FROM activities
        WHERE owner_id = %s
        """,
        (user_id,)
    )

    conn.commit()
    cur.close()
    conn.close()

def delete_dataset_record(
    dataset_name,
    owner_id
):

    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        """
        DELETE FROM datasets
        WHERE name = %s
        AND owner_id = %s
        """,
        (
            dataset_name,
            owner_id
        )
    )

    conn.commit()
    
    cur.execute(
        """
        SELECT COUNT(*)
        FROM datasets
        WHERE name = %s
        """,
        (dataset_name,)
    )
    
    cur.close()
    conn.close()
    
def rename_dataset_record(
    old_name,
    new_name,
    new_path,
    owner_id
):

    conn = get_connection()

    cur = conn.cursor()

    cur.execute(
        """
        UPDATE datasets
        SET
            name = %s,
            path = %s
        WHERE
            name = %s
            AND owner_id = %s
        """,
        (
            new_name,
            new_path,
            old_name,
            owner_id
        )
    )

    conn.commit()

    cur.close()
    conn.close()    