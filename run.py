import subprocess
import sys
import time
import os
import threading

def stream_output(process: subprocess.Popen, prefix: str):
    """
    Streams output line-by-line from a subprocess and prints it with a colored prefix.
    """
    try:
        for line in iter(process.stdout.readline, ''):
            if line:
                print(f"[{prefix}] {line.strip()}")
    except Exception:
        pass
    finally:
        try:
            process.stdout.close()
        except Exception:
            pass

def main():
    print("🚀 Initializing Counterplay AI Game Dashboard...")
    
    # Check for .env file
    env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    if os.path.exists(env_path):
        print("✅ Found local .env file.")
    else:
        print("⚠️ Warning: .env file not found. Ensure your GROQ_API_KEY is configured in the environment.")

    # Start FastAPI Backend
    # Runs: python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
    print("📡 Starting FastAPI Backend on http://127.0.0.1:8000 ...")
    backend_cmd = [
        sys.executable, "-m", 
        "uvicorn", "backend.main:app", 
        "--host", "127.0.0.1", 
        "--port", "8000"
    ]
    backend_process = subprocess.Popen(
        backend_cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1
    )

    # Start Streamlit Frontend
    # Runs: python -m streamlit run frontend/app.py
    print("🎨 Starting Streamlit Frontend on http://localhost:8501 ...")
    frontend_cmd = [
        sys.executable, "-m", 
        "streamlit", "run", 
        "frontend/app.py"
    ]
    frontend_process = subprocess.Popen(
        frontend_cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1
    )

    # Start reading stdout from subprocesses in separate threads
    t_backend = threading.Thread(target=stream_output, args=(backend_process, "Backend"), daemon=True)
    t_frontend = threading.Thread(target=stream_output, args=(frontend_process, "Frontend"), daemon=True)
    
    t_backend.start()
    t_frontend.start()

    print("\n🟢 Both servers are initializing!")
    print("   👉 Open your browser to: http://localhost:8501")
    print("   👉 Press Ctrl+C to terminate both servers concurrently.\n")

    try:
        while True:
            # Check if either process died
            backend_exit = backend_process.poll()
            frontend_exit = frontend_process.poll()
            
            if backend_exit is not None:
                print(f"❌ Backend process terminated with exit code {backend_exit}.")
                break
            if frontend_exit is not None:
                print(f"❌ Frontend process terminated with exit code {frontend_exit}.")
                break
                
            time.sleep(1)
            
    except KeyboardInterrupt:
        print("\n🛑 Keyboard interrupt received. Shutting down servers...")
        
    finally:
        # Terminate and clean up both processes
        print("🧹 Cleaning up subprocesses...")
        backend_process.terminate()
        frontend_process.terminate()
        
        # Wait for processes to exit
        backend_process.wait()
        frontend_process.wait()
        print("✅ Servers stopped. Goodbye!")

if __name__ == "__main__":
    main()
