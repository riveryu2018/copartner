# Personal Agent Demo - Backend

## 开发环境设置

1. 安装依赖：
```bash
cd backend
pip install -r requirements.txt
```

2. 配置环境变量：
```bash
cp .env.example .env
# 编辑 .env 填入你的 OPENAI_API_KEY
```

3. 运行测试：
```bash
pytest -v
pytest --cov=backend --cov-report=html
```

4. 启动开发服务器：
```bash
python main.py
```

## TDD 工作流

所有功能开发遵循 TDD 原则：
1. 先写失败的测试
2. 运行测试验证失败（红）
3. 编写最少实现代码
4. 运行测试验证通过（绿）
5. 重构优化
6. 提交代码
