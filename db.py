#创建数据库引擎，负责管理连接池和数据库交互
from sqlalchemy import create_engine
#生成会话类，用于创建与数据库的交互会话（事务）。  返回一个基类，后续定义的 ORM 模型将继承它，自动映射到数据库表。
from sqlalchemy.orm import sessionmaker, declarative_base
#从配置模块导入的配置对象（如使用 Pydantic Settings 或自定义配置），包含数据库连接参数。
from config import settings

#构造数据库 URL
DATABASE_URL = (
    f"mysql+pymysql://{settings.MYSQL_USER}:{settings.MYSQL_PASSWORD}"
    f"@{settings.MYSQL_HOST}:{settings.MYSQL_PORT}/{settings.MYSQL_DATABASE}"
    f"?charset=utf8mb4"
)

#创建数据库引擎 engine
engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True, # 每次从连接池取出连接前，先发送 "SELECT 1" 测试连接是否存活
    echo=False          # 不打印 SQL 语句日志（开发时可设为 True）
)

#创建会话工厂 SessionLocal
#返回一个类（一般命名为 SessionLocal），调用它可以创建新的数据库会话（Session 实例）。
SessionLocal = sessionmaker(
    autocommit=False, # 禁止自动提交，需手动调用 commit()
    autoflush=False, # 禁止自动 flush（先收集 SQL 再发送），需手动 flush() 或 commit()
    bind=engine # 绑定到上面创建的引擎
)

#后续定义的每个 ORM 模型（如 class User(Base):）都会继承 Base。
#Base.metadata 可用于创建所有表（Base.metadata.create_all(engine)）。
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()