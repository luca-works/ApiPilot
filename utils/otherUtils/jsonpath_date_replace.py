#!/usr/bin/python3
# -*- coding: utf-8 -*-
# @Time    : 2022/5/23 18:27
# @Author : luca
# @File    : jsonpath_date_replace
# @describe:

def jsonpath_replace(target, parts, value):
    """Update a dictionary or array without executing generated Python."""
    keys = [int(k[1:-1]) if k.startswith("[") and k.endswith("]") else k
            for k in parts if k != "$"]
    for key in keys[:-1]:
        target = target[key]
    target[keys[-1]] = value
