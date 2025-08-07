from flask import Flask, render_template, url_for, request, jsonify, redirect, flash
import json
import sqlite3
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)

import config

import models

import routes