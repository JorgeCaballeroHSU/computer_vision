if torch.cuda.is_available():
    print("GPU count:", torch.cuda.device_count())
    print("GPU name:", torch.cuda.get_device_name(0))
    print("CUDA version:", torch.version.cuda)
PY

 source /home/computer_vision/.venv/bin/activate
 /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 57485 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 
clear
 cd /home/Bodenverformung/app/backend ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 57451 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 
python -c "import main"
echo $?
pip show tensorflow
pip show tf_nightly
pip show keras
pip show keras-nightly
python - <<'PY'
import tensorflow as tf

print("module:", tf)
print("file:", getattr(tf, "__file__", None))
print("version:", getattr(tf, "__version__", None))
PY

python -X faulthandler -c "import main"
clear
python -c "import triton; print(triton.__version__)"
python -c "import torch; import triton; print(torch.__version__, triton.__version__)"
python -c "import lightning_fabric; print('OK')"
python -c "import pytorch_lightning; print('OK')"
pip uninstall -y triton
python -c "import main"
 cd /home/Bodenverformung/app/backend ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 42569 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 
 source /home/computer_vision/.venv/bin/activate
 /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 54901 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 
 source /home/computer_vision/.venv/bin/activate
 /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 58763 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 
 cd /home/Bodenverformung/app/backend ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 39739 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
wsl --status
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
 /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 56119 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 
 cd /home/Bodenverformung/app/backend ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 42155 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
 /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 34603 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 source /home/computer_vision/.venv/bin/activate
 /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 44291 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/Bodenverformung/app/backend ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 59305 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/Bodenverformung/app/backend ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 39797 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
 /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 54171 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 source /home/computer_vision/.venv/bin/activate
 cd /home/Bodenverformung/app/backend ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 58517 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/Bodenverformung/app/backend ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 42737 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
 /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 56447 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 source /home/computer_vision/.venv/bin/activate
 cd /home/Bodenverformung/app/backend ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 56995 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/Bodenverformung/app/backend ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 59785 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/Bodenverformung/app/backend ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 41727 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/Bodenverformung/app/backend ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 50213 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/Bodenverformung/app/backend ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 44357 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/Bodenverformung/app/backend ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 55267 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/Bodenverformung/app/backend ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 46987 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/Bodenverformung/app/backend ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 48511 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/Bodenverformung/app/backend ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 59407 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
<<<<<<< HEAD
 /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 33697 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
=======
>>>>>>> ComputerVision/main
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
 /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 59723 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
 /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 37501 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 57645 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 source /home/computer_vision/.venv/bin/activate
 cd /home/Bodenverformung/app/backend ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 33481 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/Bodenverformung/app/backend ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 38285 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/Bodenverformung/app/backend ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 33129 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/Bodenverformung/app/backend ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 56095 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/Bodenverformung/app/backend ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 37597 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/Bodenverformung/app/backend ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 56103 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/Bodenverformung/app/backend ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 35931 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/Bodenverformung/app/backend ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 40639 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/Bodenverformung/app/backend ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 50603 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/Bodenverformung/app/backend ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 39723 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/Bodenverformung/app/backend ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 43829 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/Bodenverformung/app/backend ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 52583 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/Bodenverformung/app/backend ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 60379 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/Bodenverformung/app/backend ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 47239 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/Bodenverformung/app/backend ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 33935 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/Bodenverformung/app/backend ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 50047 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
 /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 35699 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/Bodenverformung/app/backend ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 47731 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
Developer: Reload Window
Developer Reload Window
Reload Window
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
free -h
nproc
nvidia-smi
clear
source .venv/binactivate
source .venv/bin/activate
uvicorn app.backend.main:app --host 127.0.0.1 --port 8000
clea
clear
cd /home/Bodenverformung
source .venv/bin/activate
source .venv/bin/activate
cd /home/Bodenverformung
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
 /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 44407 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
 /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 57825 -- -m uvicorn main:app --host 0.0.0.0 --port 6000 --reload 
 source /home/computer_vision/.venv/bin/activate
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 40049 -- -m uvicorn main:app --host 0.0.0.0 --port 6000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 48551 -- -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload 
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
cd /home/Bodenverformung
source .venv/bin/activate
ls -la
source /home/computer_vision/.venv/bin/activate
cd /home/Bodenverformung
which python*
which python3
python3 --version
python3 -m uvicorn app.backend.main:app --host 127.0.0.1 --port 5000
cd /home/Bodenverformung/app/backend
python3 -m uvicorn main:app --host 127.0.0.1 --port 5000
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
python3 main.py
python3 -m uvicorn main:app --host 127.0.0.1 --port 5000
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
python3 -m uvicorn main:app --host 127.0.0.1 --port 5000
 source /home/computer_vision/.venv/bin/activate
python3 -m uvicorn main:app --host 127.0.0.1 --port 5000
 source /home/computer_vision/.venv/bin/activate
app/
python3 -m uvicorn app.backend.main:app --host 127.0.0.1 --port 5000
cd /home/Bodenverformung/app/backend
 source /home/computer_vision/.venv/bin/activate
python3 -m uvicorn app.backend.main:app --host 127.0.0.1 --port 5000
python3 -m uvicorn main:app --host 127.0.0.1 --port 5000
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
hostname -I
cd /home/Bodenverformung/app/backend
 source /home/computer_vision/.venv/bin/activate
python3 -m uvicorn main:app --host 127.0.0.1 --port 5000
cd /home/computer_vision
python3 -m uvicorn main:app --host 127.0.0.1 --port 5000
python3 -m uvicorn main:app --host 127.0.0.1 --port 5000
python3 -m uvicorn main:app --host 0.0.0.0 --port 5000
python3 -m uvicorn main:app --host 127.0.0.1 --port 5000
python3 -m uvicorn main:app --host 0.0.0.0 --port 5000
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
cd /home/Bodenverformung/app/backend
python3 -m uvicorn main:app --host 0.0.0.0 --port 5000
python3 -m uvicorn app.backend.main:app --host 127.0.0.1 --port 5000
 source /home/computer_vision/.venv/bin/activate
python3 -m uvicorn app.backend.main:app --host 127.0.0.1 --port 5000
python3 -m uvicorn main:app --host 0.0.0.1 --port 5000
python3 -m uvicorn main:app --host 0.0.0.0 --port 5000
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
<<<<<<< HEAD
 /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 52985 -- -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 60647 -- -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 37233 -- -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 56197 -- -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 45027 -- -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload 
=======
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
npm run compile
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
/home/computer_vision/.venv/bin/python /home/computer_vision/trainModel.py
git add
git add .
git commit
git push
clear
 source /home/computer_vision/.venv/bin/activate
 /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 43495 -- /home/computer_vision/Computer-Vision/templates/index.html 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 52465 -- /home/computer_vision/Computer-Vision/templates/index.html 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 41153 -- /home/computer_vision/Computer-Vision/templates/index.html 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 50281 -- /home/computer_vision/Computer-Vision/templates/index.html 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 57505 -- /home/computer_vision/Computer-Vision/templates/index.html 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 58805 -- /home/computer_vision/Computer-Vision/templates/index.html 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 51609 -- /home/computer_vision/Computer-Vision/templates/index.html 
git status
rm -rf .git
git init
git remote add origin https://github.com/JorgeCaballeroHSU/computer_vision.git
git fetch
git checkout main
git merge master
git checkout main
git merge master
git checkout main
git merge master --allow-unrelated-histories
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
 /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 54569 -- /home/computer_vision/main.py 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 55279 -- /home/computer_vision/main.py 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 55419 -- /home/computer_vision/main.py 
 source /home/computer_vision/.venv/bin/activate
 /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 54233 -- /home/computer_vision/Computer-Vision/templates/annotation.html 
npm run compile
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
 /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 60837 -- /home/computer_vision/main.py 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 58859 -- /home/computer_vision/main.py 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 41741 -- /home/computer_vision/main.py 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 40555 -- /home/computer_vision/main.py 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 42697 -- /home/computer_vision/main.py 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 36543 -- /home/computer_vision/main.py 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 34711 -- /home/computer_vision/main.py 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 41425 -- /home/computer_vision/main.py 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 57427 -- /home/computer_vision/main.py 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 39169 -- /home/computer_vision/main.py 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 45331 -- /home/computer_vision/main.py 
pip install python-multipart
pip install python-multipart
pip install python-multipart
pip install --upgrade pip
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 54487 -- /home/computer_vision/main.py 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 41979 -- /home/computer_vision/main.py 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 42819 -- /home/computer_vision/main.py 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 46177 -- /home/computer_vision/main.py 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 33067 -- /home/computer_vision/main.py 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 59893 -- /home/computer_vision/main.py 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 34417 -- /home/computer_vision/main.py 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 37289 -- /home/computer_vision/main.py 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 39191 -- /home/computer_vision/main.py 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 39811 -- /home/computer_vision/main.py 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 40477 -- /home/computer_vision/main.py 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 37881 -- /home/computer_vision/main.py 
pip install jinja2 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 47899 -- /home/computer_vision/main.py 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 59369 -- /home/computer_vision/main.py 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 51181 -- /home/computer_vision/main.py 
uvicorn main:app --host 0.0.0.0 --port 5000 --reload
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 37309 -- /home/computer_vision/main.py 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 57795 -- /home/computer_vision/main.py 
PS Microsoft.PowerShell.Core\FileSystem::\\wsl.localhost\Ubuntu\home\computer_vision> uvicorn main:app --host 0.0.0.0 --port 5000 --reload
uvicorn : Die Benennung "uvicorn" wurde nicht als Name eines Cmdlet, einer Funktion, einer Skriptdatei oder eines
ausführbaren Programms erkannt. Überprüfen Sie die Schreibweise des Namens, oder ob der Pfad korrekt ist (sofern
enthalten), und wiederholen Sie den Vorgang.
In Zeile:1 Zeichen:1
+ uvicorn main:app --host 0.0.0.0 --port 5000 --reload
+ ~~~~~~~
    + CategoryInfo          : ObjectNotFound: (uvicorn:String) [], CommandNotFoundException
    + FullyQualifiedErrorId : CommandNotFoundException
PS Microsoft.PowerShell.Core\FileSystem::\\wsl.localhost\Ubuntu\home\computer_vision>cleart
clear
uvicorn main:app --host 0.0.0.0 --port 5000 --reload
npm run compile
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
uvicorn main:app --host 0.0.0.0 --port 5000
uvicorn main:app --host 0.0.0.0 --port 5000
uvicorn main:app --host 0.0.0.0 --port 5000
uvicorn main:app --host 0.0.0.0 --port 5000
uvicorn main:app --host 0.0.0.0 --port 5000
uvicorn main:app --host 0.0.0.0 --port 5000
uvicorn main:app --host 0.0.0.0 --port 5000
uvicorn main:app --host 0.0.0.0 --port 8080
 source /home/computer_vision/.venv/bin/activate
 /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 34101 -- /home/computer_vision/app/Sockets/SocketServer.py 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 43585 -- /home/computer_vision/app/Sockets/SocketServer.py 
uvicorn main:app --host 0.0.0.0 --port 5000 --reload
uvicorn main:app --host 0.0.0.0 --port 5000 --reload
uvicorn main:app --host 0.0.0.0 --port 5000 --reload
clear
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 55795 -- /home/computer_vision/main.py 
clear
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 52691 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 49469 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 47429 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 60507 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 44185 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 50095 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 36345 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 47767 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 41509 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 52691 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 60749 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 39489 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 45693 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 38687 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 60731 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 36577 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 34007 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 40311 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 57685 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 50753 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 51395 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 53681 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 45953 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 41897 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 source /home/computer_vision/.venv/bin/activate
 /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 51639 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
 /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 40087 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 35863 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 37991 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
 /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 53269 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 57483 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 45063 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 34213 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 60839 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 39817 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 34985 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 45377 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 34833 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 48921 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 58341 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 59347 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 38589 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 42685 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 33069 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 37889 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 48425 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 43627 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 48309 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 50221 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 45699 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 59123 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 50335 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 source /home/computer_vision/.venv/bin/activate
 /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 49385 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
 /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 40369 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 38395 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 51269 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 33551 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 56203 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 55777 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 35841 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 43407 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 42217 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 52071 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 49747 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 52759 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 36113 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 48075 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 58707 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 39421 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 57181 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 41135 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 53783 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 36881 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 40415 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 58809 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 57507 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 35903 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 48531 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 56683 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 52679 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 38433 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 52561 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 42609 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 38571 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 35013 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
 /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 42367 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 35767 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 41441 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
clear
clear
clear
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 45393 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
clear
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 40419 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 40393 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 49081 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 35351 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 58157 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 56499 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 35287 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
 /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 54637 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 47393 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 40367 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 42673 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 36091 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 57401 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 38661 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 55539 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 37119 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 53475 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 40163 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 34565 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 43819 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
 /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 47041 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
>>>>>>> ComputerVision/main
 source /home/computer_vision/.venv/bin/activate
git status
git branch backup-before-sync
git fetch origin
git remote -v
git status -sb
pwd
git rev-parse --show-toplevel
pwd
git rev-parse --show-toplevel
git remote -v
git status -sb
git fetch ComputerVision
git branch -vv
git log --oneline --left-right main...ComputerVision/main
git rev-list --left-right --count main...ComputerVision/main
git status --short
git merge --no-commit --no-ff ComputerVision/main
git status --short
git merge --no-commit --no-ff ComputerVision/main
git status
git status
git status
 source /home/computer_vision/.venv/bin/activate
 source /home/computer_vision/.venv/bin/activate
 /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 34221 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 cd /home/Bodenverformung/app/backend ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 48667 -- -m uvicorn main:app --host 0.0.0.0 --port 5000 --reload 
 source /home/computer_vision/.venv/bin/activate
 /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 45809 -- -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload 
 cd /home/computer_vision ; /usr/bin/env /home/computer_vision/.venv/bin/python /home/computer_vision/.vscode-server/extensions/ms-python.debugpy-2026.6.0-linux-x64/bundled/libs/debugpy/adapter/../../debugpy/launcher 39917 -- -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload 
nvidia-smi
watch -n 1 nvidia-smi
 source /home/computer_vision/.venv/bin/activate
 command -v deactivate >/dev/null 2>&1 && deactivate
 source /home/computer_vision/.venv/bin/activate
cd /home/Bodenverformung/app/backend
tail -f training_worker.log
