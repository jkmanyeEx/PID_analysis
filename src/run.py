import argparse
import shlex
import sys
from pathlib import Path

sys.dont_write_bytecode = True
from simulation import run_simulation

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="PID cart simulation")

    parser.add_argument("--x_r", type=float, default=10, help="Target position (m)")
    parser.add_argument("--m", type=float, default=1, help="Cart mass (kg)")
    parser.add_argument("--t_end", type=float, help="Simulation end time (s)")
    parser.add_argument("--dt", type=float, default=0.01, help="Time step (s)")

    parser.add_argument("--k_p", type=float, default=10, help="P coefficient (N/m)")
    parser.add_argument("--k_i", type=float, default=1, help="I coefficient (N/(m*s))")
    parser.add_argument("--k_d", type=float, default=5, help="D coefficient (N*s/m)")

    parser.add_argument("--disturbance", type=str, choices=["none", "impulse", "continuous"], default="impulse", help="Disturbance type")

    parser.add_argument("--impulse_start", type=float, default=5, help="Impulse disturbance start time (s)")
    parser.add_argument("--impulse_duration", type=float, default=0.1, help="Impulse disturbance duration (s)")
    parser.add_argument("--impulse_amp", type=float, default=10, help="Impulse disturbance amplitude (N)")

    parser.add_argument("--continuous_start", type=float, default=5, help="Continuous disturbance start time (s)")
    parser.add_argument("--continuous_end", type=float, help="Continuous disturbance end time (s)")
    parser.add_argument("--continuous_amp", type=float, default=10, help="Continuous disturbance amplitude (N)")

    output_dir = Path(__file__).resolve().parent.parent / 'experiments'
    parser.add_argument("--output_dir", default=output_dir, help="Directory to save the data")
    parser.add_argument("--name", type=str, help="Name of the simulation")
    parser.add_argument("--batch", action="store_true", help="Save as part of the experiment set")

    args = parser.parse_args()

    if args.t_end is None:
        if args.disturbance == "impulse":
            args.t_end = args.impulse_start + 60
        elif args.disturbance == "continuous":
            args.t_end = args.continuous_start + 60
        else:
            args.t_end = 60
    if args.continuous_end is None:
        args.continuous_end = args.t_end

    run_simulation(args, shlex.join(["python3", "run.py"] + sys.argv[1:]))
