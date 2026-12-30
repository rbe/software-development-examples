C     THE AVERAGE OF FIVE TEMPERATURES                                  00000010
      REAL T, SUM                                                       00000020
      INTEGER I                                                         00000030
      SUM = 0.0                                                         00000040
      DO 10 I = 1, 5                                                    00000050
      READ (5, 20) T                                                    00000060
   10 SUM = SUM + T                                                     00000070
      WRITE (6, 30) SUM / 5.0                                           00000080
   20 FORMAT (F3.1)                                                     00000090
   30 FORMAT (9H AVERAGE , F5.1)                                        00000100
      STOP                                                              00000110
      END                                                               00000120
