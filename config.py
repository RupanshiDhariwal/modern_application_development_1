from dotenv import load_dotenv
from os import getenv
from app import app

load_dotenv()

print('DATABASE_URI:', getenv('SQLALCHEMY_DATABASE_URI') )
print('TRACK_MODIFICATIONS:', getenv('SQLALCHEMY_TRACK_MODIFICATIONS'))
print('SECRET_KEY:', getenv('SECRET_KEY'))

app.config['SQLALCHEMY_DATABASE_URI'] = getenv('SQLALCHEMY_DATABASE_URI')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = getenv('SQLALCHEMY_TRACK_MODIFICATIONS')
app.config['SECRET_KEY'] = getenv('SECRET_KEY')
print('congifured')