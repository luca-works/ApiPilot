#!/usr/bin/env python
# -*- coding: utf-8 -*-
# @Time   : 2022/3/30 14:12
# @Author : luca

import os
import pytest
import time
import allure
from threading import Thread
from werkzeug.serving import make_server
from shop import create_app
from utils.otherUtils.get_conf_data import conf
from utils.readFilesUtils.regularControl import Context
from common.setting import ConfigHandler
from utils.readFilesUtils.get_yaml_data_analysis import CaseData
from utils.cacheUtils.cacheControl import Cache
from utils.readFilesUtils.get_all_files_path import get_all_files
from utils.logUtils.logControl import WARNING, INFO, ERROR
from Enums.yamlData_enum import YAMLDate
from utils.otherUtils.allureDate.allure_tools import allure_step, allure_step_no


@pytest.fixture(scope="session", autouse=False)
def clear_report():
    try:
        for one in os.listdir(ConfigHandler.report_path + '/tmp'):
            if 'json' in one:
                os.remove(ConfigHandler.report_path + f'/tmp/{one}')
            if 'txt' in one:
                os.remove(ConfigHandler.report_path + f'/tmp/{one}')
    except Exception as e:
        print("allure数据清除失败", e)

    yield


@pytest.fixture(scope="session", autouse=True)
def write_case_process():
    """
    获取所有用例，写入用例池中
    :return:
    """

    case_data = {}
    # 循环拿到所有存放用例的文件路径
    for i in get_all_files(file_path=ConfigHandler.data_path, yaml_data_switch=True):
        # 循环读取文件中的数据
        case_process = CaseData(i).case_process(case_id_switch=True)
        # 转换数据类型
        for case in case_process:
            for k, v in case.items():
                # 判断 case_id 是否已存在
                case_id_exit = k in case_data.keys()
                # 如果case_id 不存在，则将用例写入缓存池中
                if case_id_exit is False:
                    case_data[k] = v
                # 当 case_id 为 True 存在时，则跑出异常
                elif case_id_exit is True:
                    raise ValueError(f"case_id: {k} 存在重复项, 请修改case_id\n"
                                     f"文件路径: {i}")

    Cache('case_process').set_caches(case_data)


# 定义单个标签
def pytest_configure(config):
    config.addinivalue_line(
        "markers", "smoke"
    )


@pytest.fixture(autouse=True)
def demo_store(monkeypatch, tmp_path, write_case_process):
    if conf["Env"] != "demo":
        yield
        return
    pool = Cache("case_process").get_cache()
    monkeypatch.setattr(ConfigHandler, "cache_path", str(tmp_path) + os.sep)
    Cache("case_process").set_caches(pool)
    monkeypatch.setenv("NO_PROXY", "127.0.0.1")
    with make_server("127.0.0.1", 0, create_app()) as server:
        monkeypatch.setattr(Context, "host", f"http://127.0.0.1:{server.server_port}")
        worker = Thread(target=server.serve_forever, args=(0.02,))
        worker.start()
        try:
            yield
        finally:
            server.shutdown()
            worker.join()


@pytest.fixture(scope="function", autouse=True)
def case_skip(in_data):
    """处理跳过用例"""
    if in_data['is_run'] is False:
        allure.dynamic.title(in_data[YAMLDate.DETAIL.value])
        allure_step_no(f"请求URL: {in_data[YAMLDate.IS_RUN.value]}")
        allure_step_no(f"请求方式: {in_data[YAMLDate.METHOD.value]}")
        allure_step("请求头: ", in_data[YAMLDate.HEADER.value])
        allure_step("请求数据: ", in_data[YAMLDate.DATA.value])
        allure_step("依赖数据: ", in_data[YAMLDate.DEPENDENCE_CASE_DATA.value])
        allure_step("预期数据: ", in_data[YAMLDate.ASSERT.value])
        pytest.skip()


START = time.monotonic()


def pytest_terminal_summary(terminalreporter):
    """
    收集测试结果
    """

    _PASSED = len([i for i in terminalreporter.stats.get('passed', []) if i.when != 'teardown'])
    _ERROR = len([i for i in terminalreporter.stats.get('error', []) if i.when != 'teardown'])
    _FAILED = len([i for i in terminalreporter.stats.get('failed', []) if i.when != 'teardown'])
    _SKIPPED = len([i for i in terminalreporter.stats.get('skipped', []) if i.when != 'teardown'])
    _TOTAL = _PASSED + _FAILED + _SKIPPED + _ERROR
    _TIMES = time.monotonic() - START

    INFO.logger.info(f"成功用例数: {_PASSED}")
    ERROR.logger.error(f"异常用例数: {_ERROR}")
    ERROR.logger.error(f"失败用例数: {_FAILED}")
    WARNING.logger.warning(f"跳过用例数: {_SKIPPED}")
    INFO.logger.info("用例执行时长: %.2f" % _TIMES + " s")

    try:
        _RATE = round(_PASSED / _TOTAL * 100, 2)
        INFO.logger.info("用例成功率: %.2f" % _RATE + " %")
    except ZeroDivisionError:
        INFO.logger.info("用例成功率: 0.00 %")
