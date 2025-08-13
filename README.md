## 微博发布助手

### 1.登录

直接运行`login.py`即可，也可以直接运行`main.py`进行发文（**注：**需要指定用户名）

#### 1.1 添加已有用户信息到数据表

添加已有用户到数据库，用户存在则更新 ck，不存在添加用户信息

**ck 传值兼顾两种格式：**

1. SUB=\_2A25FaSorDeRxGeBG41YV8SjEyj2IHXVkPzrjrDV6PUJbkdANLWbVkWpNQfmYzU--t2HBDOy8SaVuk3KJ45fIcWOM
2. \_2A25FaSorDeRxGeBG41YV8SjEyj2IHXVkPzrjrDV6PUJbkdANLWbVkWpNQfmYzU--t2HBDOy8SaVuk3KJ45fIcWOM

```python
# 添加已有用户到数据库，用户存在则更新ck，不存在添加用户信息
# ck 传值兼顾两种格式：
# 1. SUB=_2A25FaSorDeRxGeBG41YV8SjEyj2IHXVkPzrjrDV6PUJbkdANLWbVkWpNQfmYzU--t2HBDOy8SaVuk3KJ45fIcWOM
# 2. _2A25FaSorDeRxGeBG41YV8SjEyj2IHXVkPzrjrDV6PUJbkdANLWbVkWpNQfmYzU--t2HBDOy8SaVuk3KJ45fIcWOM
login.add_user_to_db(
    uid=6884416811,
    uck="_2A25FaSorDeRxGeBG41YV8SjEyj2IHXVkPzrjrDV6PUJbkdANLWbVkWpNQfmYzU--t2HBDOy8SaVuk3KJ45fIcWOM",
)
```

### 2.发布

配置好相关参数即可，直接运行，执行不同用户发布不同内容，使用用户名区别多个用户

### 3.滑块验证

目前试了几次，没有触发滑块，但是滑块纯算代码已经实现，详见`/utils/geetest.py`，只需要传入运营商授权给网站的`captcha_id`即可
