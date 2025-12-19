from pymtl3 import *
from pymtl3.stdlib.stream.ifcs import RecvIfcRTL, SendIfcRTL

class Downsampler( Component ):
    """
    Reduce imaginea de la 64x64 la 32x32.
    Face media a 2x2 pixeli pentru a evita aliasing-ul.
    """
    def construct( s, img_width=64 ):
        s.recv = RecvIfcRTL( mk_bits(8) )
        s.send = SendIfcRTL( mk_bits(8) )

        s.img_width = img_width
        
        # Buffer pentru a stoca o linie intreaga (pentru media pe verticala)
        s.line_buffer = [ Wire( mk_bits(8) ) for _ in range(img_width) ]
        s.ptr = Wire( mk_bits(10) )
        s.row_odd = Wire( mk_bits(1) ) # Indica daca suntem pe rand par sau impar
        s.col_odd = Wire( mk_bits(1) ) # Indica daca suntem pe coloana para sau impara

        @update_ff
        def logic():
            if s.reset:
                s.ptr <<= 0
                s.row_odd <<= 0
                s.col_odd <<= 0
            elif s.recv.val and s.send.rdy:
                # Update pointeri coloana/rand
                if s.ptr == s.img_width - 1:
                    s.ptr <<= 0
                    s.row_odd <<= ~s.row_odd
                else:
                    s.ptr <<= s.ptr + 1
                
                s.col_odd <<= ~s.col_odd
                
                # Stocam pixelul curent in buffer pentru randul urmator
                s.line_buffer[s.ptr] <<= s.recv.msg

        @update
        def output_logic():
            s.recv.rdy @= s.send.rdy
            
            # Trimitem un pixel la iesire doar o data la 2 randuri si 2 coloane (2x2)
            # Facem media simplificata intre pixelul de sus (din buffer) si cel curent
            avg = (zext(s.recv.msg, 9) + zext(s.line_buffer[s.ptr], 9)) >> 1
            s.send.msg @= avg[0:8]
            
            # Validam doar la finalul fiecarui bloc 2x2
            s.send.val @= s.recv.val & s.row_odd & s.col_odd