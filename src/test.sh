#!/bin/bash
set -eu
cd "$(dirname "$0")"

: > ../experiments/log.csv

run() {
    name=$1
    shift

    echo "Running $name with dt = $dt"
    python3 run.py --batch --name "${name}_dt$dt" --dt "$dt" "$@"
}

for dt in 0.001 0.0005; do
    run "P_setpoint" --t_end 60 --disturbance none --k_p 10 --k_i 0 --k_d 0
    run "PI_setpoint" --t_end 60 --disturbance none --k_p 10 --k_i 1 --k_d 0
    run "PD_setpoint" --t_end 60 --disturbance none --k_p 10 --k_i 0 --k_d 5
    run "PID_setpoint" --t_end 60 --disturbance none --k_p 10 --k_i 1 --k_d 5

    run "P_impulse" --x_r 0 --t_end 65 --disturbance impulse --k_p 10 --k_i 0 --k_d 0
    run "PI_impulse" --x_r 0 --t_end 65 --disturbance impulse --k_p 10 --k_i 1 --k_d 0
    run "PD_impulse" --x_r 0 --t_end 65 --disturbance impulse --k_p 10 --k_i 0 --k_d 5
    run "PID_impulse" --x_r 0 --t_end 65 --disturbance impulse --k_p 10 --k_i 1 --k_d 5

    run "P_continuous" --x_r 0 --t_end 65 --disturbance continuous --continuous_start 5 --continuous_end 65 --k_p 10 --k_i 0 --k_d 0
    run "PI_continuous" --x_r 0 --t_end 65 --disturbance continuous --continuous_start 5 --continuous_end 65 --k_p 10 --k_i 1 --k_d 0
    run "PD_continuous" --x_r 0 --t_end 65 --disturbance continuous --continuous_start 5 --continuous_end 65 --k_p 10 --k_i 0 --k_d 5
    run "PID_continuous" --x_r 0 --t_end 65 --disturbance continuous --continuous_start 5 --continuous_end 65 --k_p 10 --k_i 1 --k_d 5


    run "PID_kp5_setpoint" --t_end 60 --disturbance none --k_p 5 --k_i 1 --k_d 5
    run "PID_kp20_setpoint" --t_end 60 --disturbance none --k_p 20 --k_i 1 --k_d 5
    run "PID_ki0.5_setpoint" --t_end 60 --disturbance none --k_p 10 --k_i 0.5 --k_d 5
    run "PID_ki2_setpoint" --t_end 60 --disturbance none --k_p 10 --k_i 2 --k_d 5
    run "PID_kd2.5_setpoint" --t_end 60 --disturbance none --k_p 10 --k_i 1 --k_d 2.5
    run "PID_kd10_setpoint" --t_end 60 --disturbance none --k_p 10 --k_i 1 --k_d 10

    run "PID_kp5_impulse" --x_r 0 --t_end 65 --disturbance impulse --k_p 5 --k_i 1 --k_d 5
    run "PID_kp20_impulse" --x_r 0 --t_end 65 --disturbance impulse --k_p 20 --k_i 1 --k_d 5
    run "PID_ki0.5_impulse" --x_r 0 --t_end 65 --disturbance impulse --k_p 10 --k_i 0.5 --k_d 5
    run "PID_ki2_impulse" --x_r 0 --t_end 65 --disturbance impulse --k_p 10 --k_i 2 --k_d 5
    run "PID_kd2.5_impulse" --x_r 0 --t_end 65 --disturbance impulse --k_p 10 --k_i 1 --k_d 2.5
    run "PID_kd10_impulse" --x_r 0 --t_end 65 --disturbance impulse --k_p 10 --k_i 1 --k_d 10

    run "PID_kp5_continuous" --x_r 0 --t_end 65 --disturbance continuous --continuous_start 5 --continuous_end 65 --k_p 5 --k_i 1 --k_d 5
    run "PID_kp20_continuous" --x_r 0 --t_end 65 --disturbance continuous --continuous_start 5 --continuous_end 65 --k_p 20 --k_i 1 --k_d 5
    run "PID_ki0.5_continuous" --x_r 0 --t_end 65 --disturbance continuous --continuous_start 5 --continuous_end 65 --k_p 10 --k_i 0.5 --k_d 5
    run "PID_ki2_continuous" --x_r 0 --t_end 65 --disturbance continuous --continuous_start 5 --continuous_end 65 --k_p 10 --k_i 2 --k_d 5
    run "PID_kd2.5_continuous" --x_r 0 --t_end 65 --disturbance continuous --continuous_start 5 --continuous_end 65 --k_p 10 --k_i 1 --k_d 2.5
    run "PID_kd10_continuous" --x_r 0 --t_end 65 --disturbance continuous --continuous_start 5 --continuous_end 65 --k_p 10 --k_i 1 --k_d 10


    for k_i in 40 49.8 50 60; do
        run "PID_ki${k_i}_setpoint" --t_end 60 --disturbance none --k_p 10 --k_i "$k_i" --k_d 5
    done
done

dt=0.01
run "P_setpoint" --t_end 60 --disturbance none --k_p 10 --k_i 0 --k_d 0

dt=0.0001
run "PID_ki49.8_setpoint" --t_end 60 --disturbance none --k_p 10 --k_i 49.8 --k_d 5
