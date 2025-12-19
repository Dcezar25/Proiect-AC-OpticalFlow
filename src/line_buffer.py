from pymtl3 import *
from pymtl3.stdlib.stream.ifcs import RecvIfcRTL, SendIfcRTL

class LineBuffer( Component ):
    def construct( s, data_width=8, img_width=64 ):
        # Interfete
        s.recv = RecvIfcRTL( mk_bits(data_width) )
        s.send = SendIfcRTL( mk_bits(data_width * 3) )

        s.IMG_WIDTH = img_width
        
        # Componente Interne
        s.line_mem_1 = [ Wire( mk_bits(data_width) ) for _ in range(img_width) ]
        s.line_mem_2 = [ Wire( mk_bits(data_width) ) for _ in range(img_width) ]
        
        # Registru special: Salveaza valoarea care "cade" din bufferul 2
        # Aceasta reprezinta pixelul de pe Linia N-2 (cel mai vechi)
        s.val_popped = Wire( mk_bits(data_width) )

        s.ptr = Wire( mk_bits(32) ) 
        s.count = Wire( mk_bits(32) )

        @update_ff
        def sequential_logic():
            if s.reset:
                s.ptr <<= 0
                s.count <<= 0
                s.val_popped <<= 0
            elif s.recv.val and s.send.rdy:
                idx = int(s.ptr)
                
                # 1. SALVAM VECHILE VALORI (Pipeline)
                # Salvam ce iese din Buffer 2 inainte sa suprascriem
                s.val_popped <<= s.line_mem_2[idx]
                
                # 2. SHIFTAM DATELE
                # Buffer 2 primeste ce era in Buffer 1 (inainte de update, PyMTL gestioneaza asta corect)
                s.line_mem_2[idx] <<= s.line_mem_1[idx]
                # Buffer 1 primeste noul Input
                s.line_mem_1[idx] <<= s.recv.msg
                
                # 3. ACTUALIZAM POINTERII
                if s.ptr == s.IMG_WIDTH - 1:
                    s.ptr <<= 0
                else:
                    s.ptr <<= s.ptr + 1
                
                s.count <<= s.count + 1

        @update
        def output_logic():
            s.recv.rdy @= s.send.rdy
            
            # CALCUL INDEX CITIRE
            # Deoarece ptr a crescut deja, trebuie sa ne uitam inapoi cu 1
            r_idx = 0
            if s.ptr == 0:
                r_idx = s.IMG_WIDTH - 1
            else:
                r_idx = int(s.ptr) - 1
            
            # CONSTRUIRE FEREASTRA
            # P0 (Jos)    = Input curent (recv.msg) - Zero Latency pass-through
            # P1 (Mijloc) = Valoarea din Buffer 2 (care acum contine ce a fost in Buffer 1)
            # P2 (Sus)    = Valoarea din registrul 'popped' (ce a iesit din Buffer 2)
            
            # Nota: Accesam line_mem_2[r_idx] pentru ca acolo s-a mutat pixelul de pe Linia N-1
            p0 = s.recv.msg
            p1 = s.line_mem_2[r_idx]
            p2 = s.val_popped
            
            s.send.msg @= concat( p2, p1, p0 )
            
            # Valid dupa ce avem 2 linii pline
            s.send.val @= s.recv.val & (s.count >= (s.IMG_WIDTH * 2))

    def line_trace( s ):
        return f"In:{s.recv.msg} Out:{s.send.msg}"