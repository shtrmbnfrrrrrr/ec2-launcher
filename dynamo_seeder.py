import json
import random
import boto3
import requests
from os import getenv
from dotenv import load_dotenv
from botocore.exceptions import ClientError

load_dotenv()

TABLE_NAME = "1990s_movies"
URL = "https://raw.githubusercontent.com/prust/wikipedia-movie-data/master/movies-1990s.json"

MOODS = {
    "happy": ["Comedy", "Romance", "Adventure"],
    "sad": ["Drama", "Romance"],
    "excited": ["Action", "Adventure", "Thriller"],
    "scary": ["Horror", "Thriller"],
    "thoughtful": ["Drama", "Science Fiction"],
    "intrigued": ["Mystery", "Thriller"],
    "nostalgic": ["Drama", "Romance"],
    "inspired": ["Biography", "Drama"],
    "mysterious": ["Thriller", "Mystery"],
    "action-packed": ["Action", "Adventure", "Science Fiction"],
}


def init_client():
    return boto3.resource(
        "dynamodb",
        aws_access_key_id=getenv("aws_access_key_id"),
        aws_secret_access_key=getenv("aws_secret_access_key"),
        aws_session_token=getenv("aws_session_token"),
        region_name=getenv("aws_region_name"),
    )


def check_connection(dynamodb):
    try:
        client = dynamodb.meta.client
        client.list_tables()
        print("Connection to DynamoDB successful.")
        return True
    except ClientError as e:
        print(f"Error connecting to DynamoDB: {e}")
        return False


def create_table(dynamodb):
    try:
        existing = [t.name for t in dynamodb.tables.all()]
        if TABLE_NAME in existing:
            print(f"Table '{TABLE_NAME}' already exists.")
            return dynamodb.Table(TABLE_NAME)

        table = dynamodb.create_table(
            TableName=TABLE_NAME,
            KeySchema=[{"AttributeName": "title", "KeyType": "HASH"}],
            AttributeDefinitions=[{"AttributeName": "title", "AttributeType": "S"}],
            BillingMode="PAY_PER_REQUEST",
        )
        table.wait_until_exists()
        print(f"Table '{TABLE_NAME}' created successfully.")
        return table
    except ClientError as e:
        print(f"Error creating table: {e}")
        return None


def seed_movies(table):
    print("Fetching movie data...")
    response = requests.get(URL)
    data = json.loads(response.content.decode("utf-8"))

    # Remove duplicates by title
    seen = set()
    unique_data = []
    for item in data:
        title = item.get("title")
        if title and title not in seen:
            seen.add(title)
            unique_data.append(item)

    print(f"Seeding {len(unique_data)} unique movies into DynamoDB...")
    with table.batch_writer() as batch:
        for item in unique_data:
            batch.put_item(Item={
                "title": item.get("title"),
                "year": item.get("year"),
                "genres": item.get("genres", []),
                "cast": item.get("cast", []),
                "href": item.get("href", ""),
                "extract": item.get("extract", ""),
                "thumbnail": item.get("thumbnail", ""),
                "thumbnail_width": item.get("thumbnail_width"),
                "thumbnail_height": item.get("thumbnail_height"),
            })

    print("Seed successful.")


def view_movies_by_genre(table, genre, limit=5):
    response = table.scan(
        FilterExpression=boto3.dynamodb.conditions.Attr("genres").contains(genre),
        Limit=100,
    )
    movies = response.get("Items", [])
    matched = [m for m in movies if genre in m.get("genres", [])][:limit]

    if matched:
        print(f"\nMovies in genre '{genre}':")
        for movie in matched:
            print(f"  - {movie['title']} ({movie.get('year', 'N/A')})")
    else:
        print(f"No movies found for genre '{genre}'.")
    return matched


def suggest_movies_by_cast(table, cast_member):
    response = table.scan(
        FilterExpression=boto3.dynamodb.conditions.Attr("cast").contains(cast_member)
    )
    movies = response.get("Items", [])

    if movies:
        print(f"\nMovies featuring '{cast_member}':")
        for movie in movies:
            print(f"  - {movie['title']} ({movie.get('year', 'N/A')})")
    else:
        print(f"No movies found featuring '{cast_member}'.")
    return movies


def recommend_by_mood(table, mood):
    mood = mood.lower()
    if mood not in MOODS:
        print(f"Unknown mood '{mood}'. Available moods: {', '.join(MOODS.keys())}")
        return []

    genres = MOODS[mood]
    print(f"\nMood: '{mood}' → genres: {genres}")

    all_matches = []
    for genre in genres:
        response = table.scan(
            FilterExpression=boto3.dynamodb.conditions.Attr("genres").contains(genre)
        )
        all_matches.extend(response.get("Items", []))

    # Remove duplicates by title
    seen = set()
    unique = []
    for movie in all_matches:
        if movie["title"] not in seen:
            seen.add(movie["title"])
            unique.append(movie)

    if not unique:
        print("No movies found for this mood.")
        return []

    picks = random.sample(unique, min(2, len(unique)))
    print(f"Recommended movies for mood '{mood}':")
    for movie in picks:
        print(f"  - {movie['title']} ({movie.get('year', 'N/A')}) | Genres: {movie.get('genres', [])}")
    return picks


def main():
    dynamodb = init_client()

    if not check_connection(dynamodb):
        exit(1)

    table = dynamodb.Table(TABLE_NAME)

    print("\nAvailable moods:")
    for i, mood in enumerate(MOODS.keys(), start=1):
        print(f"  {i}. {mood}")

    mood = input("\nEnter your mood: ").strip().lower()
    recommend_by_mood(table, mood)


if __name__ == "__main__":
    main()