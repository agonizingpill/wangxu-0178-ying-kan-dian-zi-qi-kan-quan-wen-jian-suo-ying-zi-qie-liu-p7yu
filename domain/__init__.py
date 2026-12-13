"""影刊 · 电子期刊全文检索影子切流。按命令和资源名称注册业务入口。"""
from domain import index_text_handler
from domain import activate_handler
from domain import search_handler
from domain import judge_handler
from domain import inspect_handler

ACTIONS = {
    'index_text': index_text_handler,
    'activate': activate_handler,
    'search': search_handler,
    'judge': judge_handler,
    'inspect': inspect_handler,
}
TABLES = {module.TABLE: module.Model for module in ACTIONS.values()}
NAME = '影刊 · 电子期刊全文检索影子切流'
