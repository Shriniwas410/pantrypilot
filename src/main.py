import logging, sys
logging.basicConfig(level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)])

def main():
    import uvicorn
    uvicorn.run("dashboard.app:app", host="0.0.0.0", port=int(__import__('os').getenv('PORT', '8001')), reload=True)

if __name__ == "__main__":
    main()
