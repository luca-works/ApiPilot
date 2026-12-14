#!/usr/bin/python3
# -*- coding: utf-8 -*-
# @Time    : 2022/5/23 14:22
# @Author : luca
from ast import literal_eval
# @File    : teardownControl
# @describe: 请求后置处理

from jsonpath import jsonpath
from utils.requestsUtils.requestControl import RequestControl
from utils.readFilesUtils.regularControl import cache_regular, sql_regular, regular
from Enums.yamlData_enum import YAMLDate
from utils.otherUtils.jsonpath_date_replace import jsonpath_replace
from utils.assertUtils.assertControl import Assert
from utils.mysqlUtils.mysqlControl import MysqlDB
from utils.otherUtils.get_conf_data import sql_switch
from utils.logUtils.logControl import WARNING
from utils.cacheUtils.cacheControl import Cache


class TearDownHandler:
    """ 处理yaml格式后置请求 """

    @classmethod
    def get_teardown_data(cls, case_data):
        return case_data[YAMLDate.TEARDOWN.value]

    @classmethod
    def get_response_data(cls, case_data):
        return case_data['response_data']

    @classmethod
    def get_teardown_sql(cls, case_data):
        return case_data[YAMLDate.TEARDOWN_SQL.value]

    @classmethod
    def get_cache_name(cls, replace_key, resp_case_data):
        """
        获取缓存名称，并且讲提取到的数据写入缓存
        """
        if "$set_cache{" in replace_key and "}" in replace_key:
            start_index = replace_key.index("$set_cache{")
            end_index = replace_key.index("}", start_index)
            old_value = replace_key[start_index:end_index + 2]
            cache_name = old_value[11:old_value.index("}")]
            Cache(cache_name).set_caches(resp_case_data)

    @classmethod
    def regular_testcase(cls, teardown_case):
        """处理测试用例中的动态数据"""
        test_case = regular(str(teardown_case))
        test_case = literal_eval(cache_regular(str(test_case)))
        return test_case

    @classmethod
    def teardown_http_requests(cls, teardown_case):
        """发送后置请求"""
        test_case = cls.regular_testcase(teardown_case)
        res = RequestControl().http_request(yaml_data=test_case, dependent_switch=False)
        return res

    def teardown_handle(self, case_data):
        """ 后置处理逻辑 """
        # 拿到用例信息
        case_data = literal_eval(cache_regular(str(case_data)))
        _teardown_data = self.get_teardown_data(case_data)
        # 获取接口的响应内容
        _resp_data = case_data['response_data']
        # 获取接口的请求参数
        _request_data = case_data['yaml_data']['data']
        # 判断如果没有 teardown
        if _teardown_data is not None:
            # 循环 teardown中的接口
            for _data in _teardown_data:
                _case_id = _data['case_id']
                _step = _data['step']
                _teardown_case = literal_eval(Cache('case_process').get_cache())[_case_id]
                for i in _step:
                    # 判断从响应内容提取数据
                    if i['dependent_type'] == 'response':
                        _replace_key = i['replace_key']
                        _response_dependent = jsonpath(obj=_resp_data, expr=i['jsonpath'])
                        # 如果提取到数据，则进行下一步
                        if _response_dependent is not False:
                            _resp_case_data = _response_dependent[0]
                            jsonpath_replace(_teardown_case, _replace_key.split("."), _resp_case_data)
                        else:
                            raise ValueError(f"jsonpath提取失败，替换内容: {_resp_data} \n"
                                             f"jsonpath: {i['jsonpath']}")
                    # 判断请求中的数据
                    elif i['dependent_type'] == 'request':
                        _request_set_value = i['set_value']
                        _request_dependent = jsonpath(obj=_request_data, expr=i['jsonpath'])
                        if _request_dependent is not False:
                            _request_case_data = _request_dependent[0]
                            self.get_cache_name(replace_key=_request_set_value, resp_case_data=_request_case_data)
                        else:
                            raise ValueError(f"jsonpath提取失败，替换内容: {_request_data} \n"
                                             f"jsonpath: {i['jsonpath']}")

                    elif i['dependent_type'] == 'cache':
                        _cache_name = i['cache_data']
                        _replace_key = i['replace_key']
                        # 通过jsonpath判断出需要替换数据的位置
                        _change_data = _replace_key.split(".")
                        prefix, sep, name = _cache_name.partition(":")
                        raw = Cache(name if sep else prefix).get_cache()
                        jsonpath_replace(_teardown_case, _change_data, literal_eval(raw) if sep else raw)
                test_case = self.regular_testcase(_teardown_case)
                res = self.teardown_http_requests(test_case)
                for action in _step:
                    if action["dependent_type"] == "self_response":
                        values = jsonpath(res["response_data"], action["jsonpath"])
                        if not values:
                            raise ValueError(action["jsonpath"])
                        name = action["set_value"]
                        if name.startswith("$set_cache{"):
                            self.get_cache_name(name, values[0])
                        else:
                            Cache(name).set_caches(values[0])
                Assert(test_case['assert']).assert_equality(response_data=res['response_data'],
                                                            sql_data=res['sql_data'], status_code=res['status_code'])
        self.teardown_sql(case_data)

    def teardown_sql(self, case_data):
        """处理后置sql"""
        sql_data = self.get_teardown_sql(case_data)
        _response_data = case_data['response_data']
        if sql_data is not None:
            for i in sql_data:
                if sql_switch():
                    _sql_data = sql_regular(value=i, res=_response_data)
                    print(_sql_data)
                    MysqlDB().execute(_sql_data)
                else:
                    WARNING.logger.warning(f"程序中检查到您数据库开关为关闭状态，已为您跳过删除sql: {i}")
