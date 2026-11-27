#!/bin/sh
# Run the project check once in the background and record its exit status.
nohup sh -c 'bash scripts/check.sh > "$TMPDIR/t1447-check.log" 2>&1; echo "EXIT=$?" >> "$TMPDIR/t1447-check.log"' > /dev/null 2>&1 &
echo started
