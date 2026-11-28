import subprocess, sys

def main():
    subprocess.Popen([sys.executable, '-m','streamlit','run','adaptive_apex/console/app.py'])
    print('Console started. Run: python -m adaptive_apex.run_oneclick_program')

if __name__=='__main__':
    main()
