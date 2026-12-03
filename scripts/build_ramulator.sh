cd ~/aqos/ramulator2
export PATH="$HOME/aqos/.venv/bin:$PATH"
start=$(date +%s)
echo "START $(date -Is)"
cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release -DPython_EXECUTABLE=/usr/bin/python3 \
  && cmake --build build --parallel 8
rc=$?
echo "EXIT $rc ELAPSED $(( $(date +%s) - start ))s END $(date -Is)"
