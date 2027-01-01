; The ride: a street goes by, and a rider with an amplifier jumps over chickens and catches tapes.
; build.py puts it together. Nobody has to play: after a while without a button, it rides by itself.
;
; It looks up everything in tables while it runs, and draws one column of the street again in each picture. So a
; wire on the cartridge leaves traces, and they go away when the wire is gone.

ticks = $10          ; pictures since the last step of the music
beat = $11           ; the step of the music
ready = $12          ; the picture chip has shown one more
scroll = $13
page = $14
column = $15         ; the one that is drawn next
where = $16           ; and 17
pad = $18
old = $19
jump = $1a           ; the place in the jump, and 0 on the ground
height = $1b
speed = $1c
alone = $1d          ; how long nobody has pressed anything
count = $1e
dice = $1f
chirp = $20          ; how long the sound of a catch still is
place = $22          ; where the next sprite goes
tile = $23
left = $24
top_ = $25
paint = $26
rows = $27
hit = $28            ; how long the rider blinks
arp = $29
step = $2a
down = $2b           ; what makes the chip write from top to bottom: with calls once it runs, and without before
kind = $30           ; three things on the street: 0 tape, 1 tape in the air, 2 chicken
far = $33
wait = $36
digits = $3a         ; four
strip = $40          ; twenty pieces of a column
tints = $58          ; six

sprites = $0200
GROUND = 178
RIDER_X = 64

thump:
    .data thump
    .byte 0

start:
    sei
    cld
    ldx #$40
    stx $4017
    ldx #$ff
    txs
    inx
    stx $2000
    stx $2001
    stx $4010
    bit $2002
warm1:
    bit $2002
    bpl warm1
warm2:
    bit $2002
    bpl warm2
    lda #0
    tax
wipe:
    sta $00,x
    sta $0300,x
    inx
    bne wipe
    lda #$f8
hide:
    sta sprites,x
    inx
    bne hide
    ; the colours
    lda #$3f
    sta $2006
    stx $2006
colours:
    lda palette,x
    sta $2007
    inx
    cpx #32
    bne colours
    ; the sky in the first map
    lda #$20
    sta $2006
    lda #0
    sta $2006
    tax
sky1:
    lda top,x
    sta $2007
    inx
    bne sky1
sky2:
    lda top+256,x
    sta $2007
    inx
    cpx #64
    bne sky2
    ; a part of the second map that nobody should see
    lda #$24
    sta $2006
    lda #0
    sta $2006
    tax
secret1:
    txa
    and #31
    tay
    txa
    lsr a
    lsr a
    lsr a
    lsr a
    lsr a
    and #1
    bne secret2
    lda #0
    beq secret3
secret2:
    cpy #11
    bcs secret2b
    lda secret,y
    jmp secret3
secret2b:
    lda top+256,y
secret3:
    sta $2007
    inx
    bne secret1
    ; the street
    lda #$04
    sta down
    ldx #64
street:
    jsr fetch
    jsr lay
    dex
    bne street
    lda #0
    sta $2000
    lda #$20
    sta $2006
    lda #$42
    sta $2006
words:
    lda score,x
    sta $2007
    inx
    cpx #10
    bne words
    ; sprite 0 hides behind the evening sky, and tells when the picture chip has come to the street
    lda #61
    sta sprites
    lda #1
    sta sprites+1
    lda #$20
    sta sprites+2
    lda #232
    sta sprites+3
    lda #2
    sta speed
    lda #200
    sta alone
    sta far
    lda #2
    sta kind
    lda #40
    sta wait+1
    lda #120
    sta wait+2
    lda #$5b
    sta dice
    lda #$0f
    sta $4015
    lda #127
    sta beat
    lda #$8c
    sta down
    lda #$88
    sta $2000
    lda #$1e
    sta $2001

forever:
    lda ready
    beq forever
    lda #0
    sta ready
    jsr split
    jsr buttons
    jsr ride
    jsr things
    jsr draw
    jsr fetch
    jmp forever

; Waits until the chip has drawn the sky, and moves only what is below. If a wire makes that impossible, it doesn't wait forever.
split:
    ldy #8
    ldx #0
split1:
    bit $2002
    bvc split2
    dex
    bne split1
    dey
    bne split1
split2:
    ldy #8
split3:
    bit $2002
    bvs split4
    dex
    bne split3
    dey
    bne split3
split4:
    ldy #2
    ldx #116
split5:
    dex
    bne split5
    dey
    bne split5
    bit $2002
    lda scroll
    sta $2005
    lda #0
    sta $2005
    lda page
    ora #$88
    sta $2000
    rts

buttons:
    lda pad
    sta old
    lda #1
    sta $4016
    sta pad
    lsr a
    sta $4016
buttons1:
    lda $4016
    lsr a
    rol pad
    bcc buttons1
    lda pad
    beq buttons2
    lda #0
    sta alone
    rts
buttons2:
    lda alone
    cmp #200
    bcs buttons3
    inc alone
buttons3:
    rts

ride:
    ldx #2
    lda pad
    and #1
    beq ride1
    inx
ride1:
    lda pad
    and #2
    beq ride2
    dex
ride2:
    stx speed
    txa
    clc
    adc scroll
    sta scroll
    bcc ride3
    lda page
    eor #1
    sta page
ride3:
    lda hit
    beq ride3b
    dec hit
ride3b:
    lda jump
    bne ride5
    lda pad
    and #$80
    beq ride4
    lda old
    and #$80
    beq leap
ride4:
    ; nobody is there: it jumps when something comes near
    lda alone
    cmp #200
    bcc ride6
    ldx #2
ride4b:
    lda kind,x
    beq ride4c
    lda wait,x
    bne ride4c
    lda far,x
    cmp #RIDER_X+44
    bcs ride4c
    cmp #RIDER_X+30
    bcs leap
ride4c:
    dex
    bpl ride4b
    bmi ride6
leap:
    lda #1
    sta jump
ride5:
    ldx jump
    inx
    cpx #40
    bcc ride5b
    ldx #0
ride5b:
    stx jump
ride6:
    ldx jump
    lda arc,x
    sta height
    rts

; Three things come from the right, one after the other.
things:
    ldx #2
things1:
    lda wait,x
    beq things2
    dec wait,x
    bne things9
    lda #250
    sta far,x
    jsr chance
    and #3
    tay
    lda kinds,y
    sta kind,x
    jmp things9
things2:
    lda far,x
    sec
    sbc speed
    sta far,x
    cmp #6
    bcc gone
    ; does it touch the rider?
    sec
    sbc #RIDER_X-8
    cmp #28
    bcs things9
    lda kind,x
    beq things3
    cmp #1
    beq things4
    lda height
    cmp #14
    bcs things9
    lda #40
    sta hit
    bne gone
things3:
    lda height
    cmp #18
    bcs things9
    bcc catch
things4:
    lda height
    cmp #20
    bcc things9
catch:
    lda #12
    sta chirp
    ldy #3
catch1:
    lda digits,y
    clc
    adc #1
    cmp #10
    bcc catch2
    lda #0
    sta digits,y
    dey
    bpl catch1
    bmi gone
catch2:
    sta digits,y
gone:
    jsr chance
    and #63
    ora #16
    sta wait,x
things9:
    dex
    bpl things1
    rts

chance:
    lda dice
    asl a
    bcc chance1
    eor #$1d
chance1:
    eor ticks
    bne chance2
    lda #$a7
chance2:
    sta dice
    rts

draw:
    lda #4
    sta place
    lda hit
    and #4
    bne draw1
    lda #RIDER_X
    sta left
    lda #GROUND
    sec
    sbc height
    sta top_
    lda #0
    sta paint
    ldy #RIDER
    lda scroll
    and #4
    beq draw0
    ldy #RIDER2
draw0:
    sty tile
    lda #4
    jsr patch
draw1:
    ldx #2
draw2:
    lda wait,x
    bne draw5
    lda far,x
    sta left
    ldy #TAPE
    lda #1
    sta paint
    lda kind,x
    cmp #2
    bcc draw3
    ldy #CHICKEN
    lda #2
    sta paint
draw3:
    sty tile
    lda #GROUND+15
    ldy kind,x
    cpy #1
    bne draw4
    lda #GROUND-28
draw4:
    sta top_
    lda #2
    jsr patch
draw5:
    dex
    bpl draw2
    ; the places that are left over
    ldy place
    lda #$f8
draw6:
    sta sprites,y
    iny
    iny
    iny
    iny
    bne draw6
    rts

; Puts a square of a by a sprites there.
patch:
    sta count
    sta rows
    stx step
    ldy place
patch1:
    ldx count
    lda left
    pha
patch2:
    lda top_
    sta sprites,y
    lda tile
    sta sprites+1,y
    inc tile
    lda paint
    sta sprites+2,y
    lda left
    sta sprites+3,y
    clc
    adc #8
    sta left
    iny
    iny
    iny
    iny
    beq patch3
    dex
    bne patch2
    pla
    sta left
    lda top_
    clc
    adc #8
    sta top_
    dec rows
    bne patch1
    sty place
    ldx step
    rts
patch3:
    pla
    lda #252
    sta place
    ldx step
    rts

; Takes the next column of the street out of the cartridge.
fetch:
    ldy column
    iny
    tya
    and #63
    sta column
    tay
    lda column_low,y
    clc
    adc #<columns
    sta where
    lda column_high,y
    adc #>columns
    sta where+1
    ldy #19
fetch1:
    lda (where),y
    sta strip,y
    dey
    bpl fetch1
    ; the colours of the four columns that it belongs to
    lda column
    lsr a
    lsr a
    cmp #8
    bcc fetch2
    clc
    adc #56
fetch2:
    clc
    adc #16
    tay
    txa
    pha
    ldx #0
fetch3:
    lda colors,y
    sta tints,x
    tya
    clc
    adc #8
    tay
    inx
    cpx #6
    bne fetch3
    pla
    tax
    rts

; Gives it to the picture chip.
lay:
    txa
    pha
    lda column
    lsr a
    lsr a
    lsr a
    lsr a
    lsr a
    asl a
    asl a
    ora #$21
    tay
    lda down
    sta $2000
    sty $2006
    lda column
    and #31
    ora #$40
    sta $2006
    ldx #0
lay1:
    lda strip,x
    sta $2007
    lda strip+1,x
    sta $2007
    inx
    inx
    cpx #20
    bne lay1
    tya
    ora #$02
    sta where
    lda column
    and #31
    lsr a
    lsr a
    ora #$d0
    ldx #0
lay2:
    ldy where
    sty $2006
    sta $2006
    ldy tints,x
    sty $2007
    clc
    adc #8
    inx
    cpx #6
    bne lay2
    pla
    tax
    rts

nmi:
    pha
    txa
    pha
    tya
    pha
    lda ready
    bne nmi9
    sta $2003
    lda #>sprites
    sta $4014
    jsr lay
    lda #$88            ; the calls stay on all the time here, or switching them on would be another call
    sta $2000
    lda #$20
    sta $2006
    lda #$48
    sta $2006
    ldx #0
nmi1:
    lda digits,x
    clc
    adc #ZERO
    sta $2007
    inx
    cpx #4
    bne nmi1
    bit $2002
    lda #$88
    sta $2000
    lda #0
    sta $2005
    sta $2005
    lda #1
    sta ready
nmi9:
    jsr music
    pla
    tay
    pla
    tax
    pla
irq:
    rti

; ---- the music ----

music:
    inc ticks
    lda ticks
    cmp #7
    bcs music0
    jmp hum
music0:
    lda #0
    sta ticks
    ldx beat
    inx
    txa
    and #127
    sta beat
    tax
    ldy lead,x
    beq music2
    cpy #1
    beq music1
    lda #$84
    sta $4000
    lda #$08
    sta $4001
    lda low,y
    sta $4002
    lda high,y
    ora #$08
    sta $4003
    jmp music2
music1:
    lda #$b0
    sta $4000
music2:
    ldy bass,x
    beq music4
    cpy #1
    beq music3
    lda #$ff
    sta $4008
    lda high,y
    lsr a
    lda low,y
    sta $400a
    lda high,y
    ora #$08
    sta $400b
    jmp music4
music3:
    lda #$80
    sta $4008
music4:
    ldy drums,x
    beq hum
    dey
    bne music5
    ; the recorded one
    lda #$0f
    sta $4010
    lda #64
    sta $4011
    lda #0
    sta $4012
    lda #32
    sta $4013
    lda #$0f
    sta $4015
    lda #$1f
    sta $4015
    bne hum
music5:
    lda #$02
    ldx #$07
    dey
    beq music6
    lda #$00
    ldx #$03
music6:
    sta $400c
    stx $400e
    lda #$08
    sta $400f
; The second square wave runs through the tones of a chord, or chirps when a tape is caught.
hum:
    lda chirp
    beq hum1
    dec chirp
    asl a
    asl a
    asl a
    adc #24
    sta $4006
    lda #$bc
    sta $4004
    lda #$08
    sta $4005
    sta $4007
    rts
hum1:
    lda beat
    lsr a
    lsr a
    and #$1c
    sta step
    lda arp
    clc
    adc #1
    sta arp
    lsr a
    bcs hum2
    and #3
    ora step
    tax
    ldy chords,x
    lda #$34
    sta $4004
    lda #$08
    sta $4005
    lda low,y
    sta $4006
    lda high,y
    sta $4007
hum2:
    rts

; ---- what it looks up ----

palette:
    .byte $02,$14,$26,$38,$02,$07,$27,$30,$02,$0a,$2a,$16,$02,$00,$10,$30
    .byte $02,$0f,$16,$37,$02,$0f,$2c,$30,$02,$0f,$16,$28,$02,$0f,$0f,$0f
kinds:
    .byte 2,1,0,2
top:
    .data top
columns:
    .data columns
column_low:
    .data column_low
column_high:
    .data column_high
colors:
    .data colors
low:
    .data low
high:
    .data high
lead:
    .data lead
bass:
    .data bass
drums:
    .data drums
chords:
    .data chords
arc:
    .data arc
score:
    .data score
secret:
    .data secret
