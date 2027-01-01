#!/bin/sh
# Trains for 20 rounds with real processes that only talk through files, and checks the bits against one program alone.
#
#     sh examples/many/machines.sh 2        2 machines all the way
#     sh examples/many/machines.sh 2 1      2 machines for 10 rounds, then the weights move to 1 machine and it goes on
#     sh examples/many/machines.sh 4 8      4, then 8
#
# Each round: every machine runs at the same time (&), works out its chunks and leaves slope_0 ... slope_7.
# Then step adds them in the order 0 to 7 and writes weights. The file weights is the checkpoint: nothing else is kept.
set -e
root=$(cd "$(dirname "$0")/../.." && pwd)
first=${1:-2}
then=${2:-$first}
"$root/plexi" run "$root/examples/many" alone           # builds it, and says what one program alone gets
rm -f "$root/examples/many/alone"
program="$root/build/programs/many"
work=$(mktemp -d)
cd "$work"
"$program" alone > /dev/null                            # one program alone, for the bits to compare with
"$program" begin
round=0
while [ $round -lt 20 ]; do
    many=$first
    [ $round -ge 10 ] && many=$then
    rm -f slope_*
    m=0
    while [ $m -lt "$many" ]; do
        "$program" work "$m" "$many" &
        m=$((m + 1))
    done
    wait
    "$program" step > /dev/null
    round=$((round + 1))
done
if cmp -s weights alone; then
    echo "$first then $then machines: the same bits as one program alone"
else
    echo "$first then $then machines: other bits"
    exit 1
fi
rm -rf "$work"
