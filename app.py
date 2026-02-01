from flask import Flask, render_template, request, session, redirect, url_for
import pymysql
from decimal import Decimal  # 处理价格精度，避免浮点误差

# 初始化Flask应用，开启会话（用于存储购物车）
app = Flask(__name__)
# 会话秘钥（必须设置，用于加密会话数据，可随便写一串字符）
app.secret_key = 'restaurant_123456_abcdef'

# MySQL数据库配置（替换成你的MySQL密码）
MYSQL_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '123456',  # 关键：替换成自己的MySQL密码
    'database': 'restaurant',
    'charset': 'utf8mb4'  # 解决中文编码问题
}

# 连接MySQL数据库的工具函数（复用代码，避免重复编写）
def get_mysql_conn():
    try:
        conn = pymysql.connect(**MYSQL_CONFIG)
        return conn
    except Exception as e:
        print(f"数据库连接失败：{e}")
        return None

# 首页：展示所有菜品分类和菜品，加载购物车
@app.route('/')
def index():
    # 初始化购物车（如果会话中没有，创建空字典：{菜品ID: {名称:xxx, 价格:xxx, 数量:xxx}}）
    if 'cart' not in session:
        session['cart'] = {}
    
    # 查询所有菜品数据
    conn = get_mysql_conn()
    if not conn:
        return "数据库连接失败，请检查配置！"
    cursor = conn.cursor(pymysql.cursors.DictCursor)  # 用字典游标，返回结果是字典（更易读取）
    cursor.execute("SELECT * FROM dishes ORDER BY category, id")
    dishes = cursor.fetchall()  # 结果：[{'id':1, 'name':'麻辣小龙虾', ...}, ...]
    cursor.close()
    conn.close()

    # 提取所有菜品分类（去重），用于前端分类展示
    categories = list(set([dish['category'] for dish in dishes]))
    categories.sort()  # 排序

    # 计算购物车总价
    total_price = Decimal('0.00')
    for dish_info in session['cart'].values():
        total_price += Decimal(str(dish_info['price'])) * dish_info['num']

    # 渲染点餐页面，传递菜品、分类、购物车、总价
    return render_template('index.html', 
                           dishes=dishes, 
                           categories=categories,
                           cart=session['cart'],
                           total_price=total_price)

# 加购菜品接口：接收菜品ID，更新购物车
@app.route('/add/<int:dish_id>', methods=['POST'])
def add_to_cart(dish_id):
    # 初始化购物车
    session['cart'] = session.get('cart', {})  # 兜底写法：有则取，无则建空字典
    
    # 查询当前菜品的信息
    conn = get_mysql_conn()
    if not conn:
        session['cart'] = session.get('cart', {})
        return redirect(url_for('index'))  # 数据库连不上也重定向，避免卡页
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    cursor.execute("SELECT * FROM dishes WHERE id = %s", (dish_id,))
    dish = cursor.fetchone()
    cursor.close()
    conn.close()

    # 菜品存在则更新购物车，不存在直接重定向
    if dish:
        dish_id_str = str(dish_id)  # 统一转字符串，避免键类型不一致
        if dish_id_str in session['cart']:
            session['cart'][dish_id_str]['num'] += 1
        else:
            session['cart'][dish_id_str] = {
                'name': dish['name'],
                'price': float(dish['price']),
                'num': 1
            }
    # 无论菜品是否存在，最后都强制重定向回首页（核心！刷新购物车）
    return redirect(url_for('index'))

# 减少菜品数量接口：接收菜品ID，数量-1（最少1）
@app.route('/minus/<int:dish_id>', methods=['POST'])
def minus_from_cart(dish_id):
    session['cart'] = session.get('cart', {})
    dish_id_str = str(dish_id)
    # 购物车有该菜品才减数量
    if dish_id_str in session['cart'] and session['cart'][dish_id_str]['num'] > 1:
        session['cart'][dish_id_str]['num'] -= 1
    # 强制重定向回首页
    return redirect(url_for('index'))

# 清空购物车接口
@app.route('/clear', methods=['POST'])
def clear_cart():
    # 直接清空购物车
    session['cart'] = {}
    # 强制重定向回首页
    return redirect(url_for('index'))

# ========== 新增：提交订单接口 ==========
@app.route('/submit', methods=['POST'])
def submit_order():
    # 初始化购物车，避免读取错误
    session['cart'] = session.get('cart', {})
    # 校验：购物车为空则返回失败
    if not session['cart']:
        return "empty"
    # 订单提交逻辑（新手版：临时提示，后续可扩展为写入MySQL订单表）
    # 这里可以加：生成订单号、写入订单表、关联用户等逻辑
    # 提交成功后清空购物车
    session['cart'] = {}
    # 返回成功标识
    return "success"

# 启动应用
if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0')