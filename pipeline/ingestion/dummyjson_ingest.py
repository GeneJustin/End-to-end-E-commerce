import pandas as pd
import requests

def ingest_dummy():
    dummyjson = "https://dummyjson.com/products"

    response = requests.get(dummyjson,timeout=30)
    response.raise_for_status()
    data = response.json()
    df = pd.DataFrame(data['products'])

    return df[['id','title','description','category','price','discountPercentage','rating','tags','stock','brand','availabilityStatus','minimumOrderQuantity']]