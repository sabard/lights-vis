import fcntl, os
import errno
# https://github.com/Maxmad68/PyTouchBar/wiki/Populate-TouchBar
# import PyTouchBar as ptb  # TODO not working
import socket
import time

import pygame

UDP_IP = "127.0.0.1"
UDP_PORT_STRIP = 21324
UDP_PORT_PAR = 21325

# STRIP_LEN_PX = 1920
# STRIP_WIDTH_PX = 50

NUM_STRIPS = 2
STRIP_SIZE = 8
STRIP_PX_SIZE = 50

SCREEN_WIDTH = 1200
SCREEN_HEIGHT = 900

NUM_PARS = 4
PAR_PX_SIZE = 100

STRIP_LEN_LEDS = 120
# PX_PER_LED = STRIP_LEN_PX // STRIP_LEN_LEDS

WARLS = 1  # WLED WARLS protocol
DRGBW = 3


# initialize UDP
sock_strip = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock_strip.bind((UDP_IP, UDP_PORT_STRIP))
fcntl.fcntl(sock_strip, fcntl.F_SETFL, os.O_NONBLOCK)

sock_par = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock_par.bind((UDP_IP, UDP_PORT_PAR))
fcntl.fcntl(sock_par, fcntl.F_SETFL, os.O_NONBLOCK)

# TODO do nonblocking
# https://stackoverflow.com/questions/16745409/what-does-pythons-socket-recv-return-for-non-blocking-sockets-if-no-data-is-r
# sock.setblocking(False)

# initialize pygame
pygame.init()

surface = pygame.display.set_mode(
    (SCREEN_WIDTH, SCREEN_HEIGHT),
    # pygame.NOFRAME
)

# TODO switch orientation
# surface = pygame.display.set_mode(
#     (STRIP_LEN_PX * NUM_STRIPS, STRIP_WIDTH_PX),
#     # pygame.NOFRAME
# )
# TODO for noframe support:
# https://stackoverflow.com/questions/57674156/how-to-move-a-no-frame-pygame-windows-when-user-clicks-on-it

# ptb.prepare_pygame()


# lbl1 = ptb.TouchBarItems.Label(text='Hello')
# space = TouchBarSpace.Flexible()
# lbl2 = ptb.TouchBarItems.Label(text='World')
# ptb.set_touchbar([lbl1])#, space, lbl2])

while True:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
    break

def draw_strip_data(data):
    recv_time = time.time()
    data_len = len(data)
    data_arr = bytearray(data)

    protocol = data_arr[0]
    reset_sec = data_arr[1]
    if protocol in [WARLS, DRGBW]:
        led_data = [int(d) for d in data_arr[2:]]
    else:
        raise NotImplementedError("Protocol not supported.")

    assert len(led_data) % 4 == 0 # must have valid RGB data

    num_leds = len(led_data) // 4

    for i in range(NUM_STRIPS * STRIP_SIZE):
        start_idx = i*4
        color = led_data[start_idx:start_idx + 3]

        start_x = (i // STRIP_SIZE) * (SCREEN_WIDTH - STRIP_PX_SIZE)
        start_y = (i % STRIP_SIZE) * STRIP_PX_SIZE

        pygame.draw.rect(surface, color, pygame.Rect(
            start_x, start_y, STRIP_PX_SIZE, STRIP_PX_SIZE,
        ))

def draw_par_data(data):
    recv_time = time.time()
    data_len = len(data)
    data_arr = bytearray(data)

    protocol = data_arr[0]
    reset_sec = data_arr[1]
    if protocol == WARLS:
        led_data = [0] * NUM_PARS * 4
        for i in range(len(data_arr[2:]) // 4):
            j = 2+i*4
            led_idx = data_arr[j] * 4
            led_data[led_idx:led_idx+3] = data_arr[j+1:j+4]
    elif protocol == DRGBW:
        led_data = [int(d) for d in data_arr[2:]]
    else:
        raise NotImplementedError("Protocol not supported.")

    assert len(led_data) % 4 == 0 # must have valid RGBW data

    # print(led_data)

    for i in range(NUM_PARS):
        start_idx = i*4
        led_idx = led_data[start_idx]
        color = led_data[start_idx:start_idx + 3]

        start_x = 500
        start_y = 300

        start_x += (i % 2) * PAR_PX_SIZE
        start_y += (i // 2) * PAR_PX_SIZE

        pygame.draw.rect(surface, color, pygame.Rect(
            start_x, start_y, PAR_PX_SIZE, PAR_PX_SIZE,
        ))


while True:
    # strip data
    try:
        data, addr = sock_strip.recvfrom(1024)  # buffer size is 1024 bytes
    except socket.error as e:
        err = e.args[0]
        if err == errno.EAGAIN or err == errno.EWOULDBLOCK:
            time.sleep(0.01)
        else:
            raise e
    else:
        draw_strip_data(data)

    # # par data
    # strip data
    try:
        data, addr = sock_par.recvfrom(1024)  # buffer size is 1024 bytes
    except socket.error as e:
        err = e.args[0]
        if err == errno.EAGAIN or err == errno.EWOULDBLOCK:
            time.sleep(0.01)
        else:
            raise e
    else:
        draw_par_data(data)

    pygame.display.flip()

