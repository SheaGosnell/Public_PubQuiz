deactivate > /dev/null 2>&1

sudo apt update && sudo apt install -y \
  build-essential \
  python3-dev \
  libcairo2-dev \
  libpango1.0-dev \
  pkg-config \
  ffmpeg \
  sox \
  libsox-fmt-all \
  > /dev/null
python3 -m venv ~/venvs/pubquiz > /dev/null
source ~/venvs/pubquiz/bin/activate > /dev/null

# Upgrade pip/wheel first, then install requirements
pip install --upgrade pip setuptools wheel > /dev/null
pip install -r requirements.txt > /dev/null

