from pymtl3 import *
from pymtl3.stdlib.stream.ifcs import RecvIfcRTL, SendIfcRTL

class HSCore( Component ):
    def construct( s, alpha=10 ):
        FP_SHIFT = 12
        s.ALPHA_SQ = Wire( mk_bits(32) )
        s.ALPHA_SQ //= (alpha * alpha) 

        s.recv_grads = RecvIfcRTL( mk_bits(48) )
        s.recv_uv    = RecvIfcRTL( mk_bits(64) ) # Initial Guess
        s.send_uv    = SendIfcRTL( mk_bits(64) )
        
        # Debugging signals (optional, but good for waveforms)
        s.dbg_denom = Wire( mk_bits(32) )

        @update
        def math_logic():
            s.recv_grads.rdy @= s.send_uv.rdy
            s.recv_uv.rdy    @= s.send_uv.rdy
            
            # 1. Extragere Valori Raw (Unsigned)
            raw_ix = int(s.recv_grads.msg[0:16])
            raw_iy = int(s.recv_grads.msg[16:32])
            raw_it = int(s.recv_grads.msg[32:48])
            
            raw_u_init = int(s.recv_uv.msg[0:32])
            raw_v_init = int(s.recv_uv.msg[32:64])
            
            # 2. Conversie Manuala la Signed (Fara functii imbricate!)
            # Pentru 16 biti (Prag 32768)
            ix = raw_ix if raw_ix < 32768 else raw_ix - 65536
            iy = raw_iy if raw_iy < 32768 else raw_iy - 65536
            it = raw_it if raw_it < 32768 else raw_it - 65536
            
            # Pentru 32 biti (Prag 2147483648)
            u_init = raw_u_init if raw_u_init < 2147483648 else raw_u_init - 4294967296
            v_init = raw_v_init if raw_v_init < 2147483648 else raw_v_init - 4294967296
            
            # 3. Calcule Matematice
            
            # Numitor
            denom = int(s.ALPHA_SQ) + (ix * ix) + (iy * iy)
            if denom == 0: 
                denom = 1
            
            s.dbg_denom @= denom
            
            # Data Term: (Ix*u + Iy*v + It)
            # It trebuie shiftat pentru a fi compatibil cu u,v (Q4.12)
            term_it = it << FP_SHIFT
            data_term = (ix * u_init) + (iy * v_init) + term_it
            
            # Calcul Update (Diviziune intreaga Python //)
            # update = (Gradient * DataTerm) / Denom
            num_u = ix * data_term
            update_u = num_u // denom
            
            num_v = iy * data_term
            update_v = num_v // denom
            
            # Rezultat Final
            u_new = u_init - update_u
            v_new = v_init - update_v
            
            # Impachetare inapoi in Bits
            s.send_uv.msg @= concat( Bits32(v_new, trunc_int=True), Bits32(u_new, trunc_int=True) )
            s.send_uv.val @= s.recv_grads.val & s.recv_uv.val

    def line_trace( s ):
        return f"D:{s.dbg_denom} U:{s.send_uv.msg[0:32]}"