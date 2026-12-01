#//@ python: 3.8
#//@ fastapi: 0.110
from fastapi import Depends, FastAPI

app = FastAPI()


def get_db():
    try:
        db = connect()
        yield db
    except Exception:  #~ yield-dep-rethrow
        pass
    finally:
        db.close()


def get_conn():
    try:
        conn = connect()
        yield conn
    except Exception:
        raise
    finally:
        conn.close()


def get_swallowed():
    try:
        yield 1
    except ValueError:  #~ yield-dep-rethrow
        log("ignored")


@app.get("/items")
def items(db=Depends(get_db), conn=Depends(get_conn), n=Depends(get_swallowed)):
    return db, conn, n
