from pymtl3 import *
from pymtl3.stdlib.stream.ifcs import RecvIfcRTL, SendIfcRTL

class Upsampler( Component ):
    """
    Ia vectorii (u, v) de la 32x32 si ii proiecteaza la 64x64.
    Inmulteste valorile cu 2 (shift left) deoarece scara s-a dublat.
    """
    def construct( s ):
        s.recv = RecvIfcRTL( mk_bits(64) ) # [v, u] in Q4.12
        s.send = SendIfcRTL( mk_bits(64) )

        @update
        def logic():
            s.recv.rdy @= s.send.rdy
            
            u_coarse = s.recv.msg[0:32]
            v_coarse = s.recv.msg[32:64]
            
            # Scalare: Inmultim cu 2 (shift stanga cu 1)
            # Atentie: Lucram pe format signed, deci folosim operatori shift
            u_scaled = u_coarse << 1
            v_scaled = v_coarse << 1
            
            s.send.msg @= concat( v_scaled, u_scaled )
            s.send.val @= s.recv.val