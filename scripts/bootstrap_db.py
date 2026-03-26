from app.repository import repository


if __name__ == "__main__":
    repository.bootstrap()
    print("Database schema applied.")
