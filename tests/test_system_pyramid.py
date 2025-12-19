import sys
import os
import numpy as np

# Fix Importuri
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../golden_model')))

from pymtl3 import *
from src.pyramidal_of_top import PyramidalOpticalFlow
from generate_test_data import create_moving_square

def test_pyramid_system():
    # 1. Generare Date (Patrat miscator 64x64)
    WIDTH = 64
    # Shift X=1 (Viteza u=1.0)
    im1, im2 = create_moving_square(size=WIDTH, shift_x=1, shift_y=0)
    
    pixels_curr = im2.flatten()
    pixels_prev = im1.flatten()
    
    # 2. Initializare Hardware (Piramida)
    print("\nInitializing Pyramidal Optical Flow")
    dut = PyramidalOpticalFlow( width=WIDTH )
    dut.elaborate()
    dut.apply( DefaultPassGroup() )
    dut.sim_reset()
    
    print("Start Simulation")
    
    dut.send_uv.rdy @= 1
    output_u = []
    
    total_pixels = len(pixels_curr)
    curr_idx = 0
    prev_idx = 0
    results_collected = 0
    
    # Timeout mai mare pentru ca pipeline-ul e mai adanc (Downsampler + Coarse + Upsampler + Fine)
    max_cycles = total_pixels + 4000 
    
    for cycle in range(max_cycles):
        # 1. Alimentare
        if curr_idx < total_pixels:
            dut.recv_curr.msg @= int(pixels_curr[curr_idx])
            dut.recv_curr.val @= 1
        else:
            dut.recv_curr.val @= 0 
            
        if prev_idx < total_pixels:
            dut.recv_prev.msg @= int(pixels_prev[prev_idx])
            dut.recv_prev.val @= 1
        else:
            dut.recv_prev.val @= 0
            
        dut.sim_tick()
        
        # 2. Incrementare indecsi (Backpressure check)
        if dut.recv_curr.val and dut.recv_curr.rdy:
            curr_idx += 1
        if dut.recv_prev.val and dut.recv_prev.rdy:
            prev_idx += 1
            
        # 3. Colectare Output
        if dut.send_uv.val:
            raw_u = int(dut.send_uv.msg[0:32])
            
            # Conversie Signed 32-bit
            if raw_u > 2147483647: raw_u -= 4294967296
            
            # Conversie la float (Q4.12 -> / 4096)
            u_float = raw_u / 4096.0
            output_u.append(u_float)
            results_collected += 1
            
        if results_collected >= total_pixels:
            break
            
    print(f"Simulation finished. Processed {results_collected}/{total_pixels} pixels.")
    
    # 4. Analiza Rezultate
    u_arr = np.array(output_u)
    max_u = np.max(u_arr)
    avg_u = np.mean(np.abs(u_arr))
    
    print(f"Max U detected (Pyramid): {max_u:.4f}")
    
    # La single-scale aveam ~0.5.
    # La piramida, ar trebui sa fim mai aproape de 1.0 (ex: > 0.6)
    if max_u > 0.6:
        print(">>> SUCCESS: Pyramidal approach improved detection magnitude!")
    else:
        print(">>> WARNING: Magnitude similar to single-scale. Check connections.")

if __name__ == "__main__":
    test_pyramid_system()