"""
线程池异步执行组件

提供简洁的异步任务执行接口，开发者调用即可在线程池中执行任务。

功能特性:
- 基于 ThreadPoolExecutor 实现
- 默认使用 CPU 核心数 * 2 作为工作线程数
- 支持异步执行和回调函数
- 提供优雅关闭机制

使用示例:
    from src.utils.async_helper import AsyncHelper

    # 异步执行函数
    future = AsyncHelper.run_async(heavy_task, data)
    result = future.result()

    # 带回调执行
    def on_complete(result):
        print(f"任务完成: {result}")

    AsyncHelper.run_with_callback(heavy_task, on_complete, data)

    # 关闭线程池
    AsyncHelper.shutdown(wait=True)
"""

import os
import atexit
from concurrent.futures import ThreadPoolExecutor, Future
from typing import Callable, Any, Optional


# ------------------------------------------------------------------------------
# 配置常量
# ------------------------------------------------------------------------------

# 默认工作线程数: CPU 核心数 * 2
DEFAULT_MAX_WORKERS: int = os.cpu_count() * 2 if os.cpu_count() else 4

# 线程名前缀
THREAD_NAME_PREFIX: str = "AsyncHelper"

# 关闭等待超时时间（秒）
SHUTDOWN_TIMEOUT: float = 5.0


# ------------------------------------------------------------------------------
# AsyncHelper 类
# ------------------------------------------------------------------------------


class AsyncHelper:
    """
    异步任务执行器

    提供静态方法用于在线程池中执行异步任务
    """

    # 类级别的线程池实例
    _executor: Optional[ThreadPoolExecutor] = None

    @classmethod
    def get_executor(cls) -> ThreadPoolExecutor:
        """
        获取或创建线程池执行器

        使用单例模式确保整个应用只有一个线程池实例

        Returns:
            ThreadPoolExecutor 实例
        """
        if cls._executor is None:
            cls._executor = ThreadPoolExecutor(
                max_workers=DEFAULT_MAX_WORKERS, thread_name_prefix=THREAD_NAME_PREFIX
            )
            # 注册退出时自动关闭线程池
            atexit.register(cls.shutdown, wait=True)

        return cls._executor

    @classmethod
    def run_async(cls, func: Callable, *args, **kwargs) -> Future:
        """
        异步执行函数

        将函数提交到线程池中异步执行，返回 Future 对象

        Args:
            func: 要执行的函数
            *args: 位置参数
            **kwargs: 关键字参数

        Returns:
            Future 对象，可用于获取执行结果

        使用示例:
            future = AsyncHelper.run_async(process_data, data)
            result = future.result()  # 阻塞获取结果
        """
        executor = cls.get_executor()
        return executor.submit(func, *args, **kwargs)

    @classmethod
    def run_with_callback(
        cls, func: Callable, callback: Callable, *args, **kwargs
    ) -> Future:
        """
        异步执行函数，完成后调用回调

        将函数提交到线程池中异步执行，任务完成后自动调用回调函数

        Args:
            func: 要执行的函数
            callback: 任务完成后的回调函数
            *args: 位置参数
            **kwargs: 关键字参数

        Returns:
            Future 对象

        使用示例:
            def on_complete(result):
                print(f"任务完成: {result}")

            AsyncHelper.run_with_callback(heavy_task, on_complete, data)
        """

        def wrap_callback(future: Future) -> None:
            """包装回调函数，处理异常"""
            try:
                result = future.result()
                callback(result)
            except Exception as e:
                # 回调函数接收 None 表示执行失败
                try:
                    callback(None)
                except Exception:
                    pass  # 忽略回调执行失败

        future = cls.run_async(func, *args, **kwargs)
        future.add_done_callback(wrap_callback)
        return future

    @classmethod
    def map(
        cls,
        func: Callable,
        *iterables,
        timeout: Optional[float] = None,
        chunksize: int = 1,
    ):
        """
        在多个输入上并行执行函数

        类似于内置的 map() 函数，但在线程池中并行执行

        Args:
            func: 要执行的函数
            *iterables: 输入的可迭代对象
            timeout: 超时时间（秒）
            chunksize: 每个工作线程处理的数据块大小

        Returns:
            结果迭代器
        """
        executor = cls.get_executor()
        return executor.map(func, *iterables, timeout=timeout, chunksize=chunksize)

    @classmethod
    def shutdown(cls, wait: bool = True) -> None:
        """
        关闭线程池

        关闭线程池，停止接受新任务

        Args:
            wait: 是否等待所有任务完成后关闭

        使用示例:
            # 等待所有任务完成
            AsyncHelper.shutdown(wait=True)

            # 立即关闭
            AsyncHelper.shutdown(wait=False)
        """
        if cls._executor is not None:
            cls._executor.shutdown(wait=wait)
            cls._executor = None

    @classmethod
    def get_worker_count(cls) -> int:
        """
        获取当前工作线程数

        Returns:
            工作线程数量
        """
        if cls._executor is None:
            return 0
        return cls._executor._max_workers  # type: ignore

    @classmethod
    def is_running(cls) -> bool:
        """
        检查线程池是否正在运行

        Returns:
            如果线程池已创建且未关闭返回 True
        """
        return cls._executor is not None


# ------------------------------------------------------------------------------
# 模块级别便捷函数
# ------------------------------------------------------------------------------


def run_async(func: Callable, *args, **kwargs) -> Future:
    """
    异步执行函数的便捷函数

    实际调用 AsyncHelper.run_async()

    Args:
        func: 要执行的函数
        *args: 位置参数
        **kwargs: 关键字参数

    Returns:
        Future 对象
    """
    return AsyncHelper.run_async(func, *args, **kwargs)


def run_with_callback(func: Callable, callback: Callable, *args, **kwargs) -> Future:
    """
    异步执行并调用回调的便捷函数

    实际调用 AsyncHelper.run_with_callback()

    Args:
        func: 要执行的函数
        callback: 回调函数
        *args: 位置参数
        **kwargs: 关键字参数

    Returns:
        Future 对象
    """
    return AsyncHelper.run_with_callback(func, callback, *args, **kwargs)


def shutdown(wait: bool = True) -> None:
    """
    关闭线程池的便捷函数

    实际调用 AsyncHelper.shutdown()

    Args:
        wait: 是否等待所有任务完成
    """
    AsyncHelper.shutdown(wait=wait)
