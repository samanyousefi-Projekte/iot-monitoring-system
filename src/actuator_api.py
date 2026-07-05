from fastapi import FastAPI
from pydantic import BaseModel
from fastapi import HTTPException
app = FastAPI()


# Data model for actuator control
class ActuatorRequest(BaseModel):
    action: str  # Actions: "activate" or "deactivate"
    actuator: str  # Actuator type: e.g., "fan", "lamp", "pump"

@app.get("/")
async def root():
    #Root endpoint to check if the API is running.
    return {"message": "FastAPI is running!"}

@app.post("/actuator")
async def control_actuator(request: ActuatorRequest):
    """Endpoint to control actuators."""
    if request.action not in ["activate", "deactivate"]:
        raise HTTPException(status_code=400, detail="Invalid action")
    
    valid_actuators = ["fan", "lamp", "pump"]
    if request.actuator not in valid_actuators:
        raise HTTPException(status_code=400, detail="Invalid actuator")
    
    # Simulate actuator control
    print(f"Action: {request.action}, Actuator: {request.actuator}")

    # Simulate response
    return {
        "status": "success",
        "message": f"{request.actuator.capitalize()} has been {request.action}d."
    }
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
