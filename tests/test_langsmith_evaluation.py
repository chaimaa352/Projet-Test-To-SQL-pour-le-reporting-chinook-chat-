from dotenv import load_dotenv
load_dotenv(override=True)

from langsmith import Client

client = Client()

try:
    datasets = list(client.list_datasets(limit=5))
    print("Connexion réussie !")
    print("Nombre de datasets récupérés :", len(datasets))

except Exception as e:
    print("Erreur :", repr(e))