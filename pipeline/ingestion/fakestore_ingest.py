import pandas as pd
import requests

def ingest_fake():
    fstore = "https://fakestoreapi.com/products"
    response = requests.get(fstore,timeout=30)
    response.raise_for_status()

    data = response.json()
    dfstore = pd.DataFrame(data)
    rate=[]
    count=[]
    for i in dfstore['rating']:
        rate.append(i['rate'])
        count.append(i['count'])
    dfstore['rate'] = rate
    dfstore['count'] = count
    dfstore = dfstore.drop(columns=['rating'])

    return dfstore