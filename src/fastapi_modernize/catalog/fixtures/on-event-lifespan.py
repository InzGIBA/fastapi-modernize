#//@ python: 3.8
#//@ fastapi: 0.104
from fastapi import FastAPI

app = FastAPI()


@app.on_event("startup")  #~ on-event-lifespan
def startup():
    pass


@app.on_event("shutdown")  #~ on-event-lifespan
def shutdown():
    pass


bus.on_event("startup")
app.on_event("tick")
app.add_event_handler("startup", prepare)  #~ on-event-lifespan
app.add_event_handler("tick", other)
