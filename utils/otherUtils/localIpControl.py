#!/usr/bin/env python
# -*- coding: utf-8 -*-
# @Time   : 2022/4/28 15:41
# @Author : luca

import socket


def get_host_ip():
    """
    查询本机ip地址
    :return:
    """
    return socket.gethostbyname(socket.gethostname())
