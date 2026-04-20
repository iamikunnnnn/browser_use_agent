from selenium import webdriver
from selenium.webdriver.edge.options import Options
import time
def connect():

    options = Options()
    driver = webdriver.Edge(options=options)
    return driver
