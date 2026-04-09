from fastapi import FastAPI, Request, BackgroundTasks
from fastapi.responses import HTMLResponse
import os
import signal
import time
from utils import decrypt_payload, save_token

app = FastAPI()

def shutdown_server():
    """Wait briefly, then send SIGINT to gracefully stop Uvicorn."""
    time.sleep(1)
    os.kill(os.getpid(), signal.SIGINT)

@app.get("/oauth/callback")
async def oauth_callback(request: Request, background_tasks: BackgroundTasks):
    """
    Receives the ReturnParameter from Swastika and saves the token.
    Then shuts down the server.
    """
    return_parameter = request.query_params.get("ES")
    print(request.query_params)
    
    if not return_parameter:
        return HTMLResponse("<h2>Error: Missing ES parameter</h2>", status_code=400)
    
    try:
        # Decrypt the payload
        return_parameter = return_parameter.replace(" ", "+")
        decrypted_data = decrypt_payload(return_parameter)
        
        # Save token
        save_token(decrypted_data)
        
        # Schedule the shutdown task
        background_tasks.add_task(shutdown_server)
        
        return HTMLResponse("""
            <html>
                <body style='font-family: sans-serif; text-align: center; margin-top: 50px;'>
                    <h2 style='color: green;'>Authentication Successful!</h2>
                    <p>You can close this window now. The application will continue.</p>
                </body>
            </html>
        """)
        
    except Exception as e:
        return HTMLResponse(f"<h2>Authentication Failed</h2><p>Error decrypting payload: {str(e)}</p>", status_code=500)


@app.get("/")
async def root():
    return HTMLResponse("<h1>Hello World</h1>")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
