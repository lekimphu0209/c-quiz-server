# -*- coding: utf-8 -*-
"""Chụp kiểm chứng dashboard mới + modal luyện tập."""
import os
import sys
import time

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from test_web_ui import make_driver, login, click_button, reset_rooms  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'shots')
os.makedirs(OUT, exist_ok=True)

drv = make_driver()
try:
    drv.execute_script = drv.execute_script  # noqa
    reset_rooms()
    login(drv, 'student01')
    time.sleep(1.5)
    drv.execute_script("document.documentElement.classList.remove('dark')")
    time.sleep(0.4)
    drv.save_screenshot(os.path.join(OUT, 'dash-new.png'))
    print('saved dash-new.png')

    # mở modal luyện tập
    click_button(drv, 'Luyện tập')
    time.sleep(0.9)
    drv.save_screenshot(os.path.join(OUT, 'dash-practice-modal.png'))
    print('saved dash-practice-modal.png')

    # dark mode dashboard
    drv.execute_script("document.querySelector('button[title*=giao')?.click()")
    time.sleep(0.5)
    # fallback: thêm class dark trực tiếp
    drv.execute_script("document.documentElement.classList.add('dark')")
    # đóng modal bằng ESC
    from selenium.webdriver.common.keys import Keys
    from selenium.webdriver.common.by import By
    drv.find_element(By.TAG_NAME, 'body').send_keys(Keys.ESCAPE)
    time.sleep(0.6)
    drv.save_screenshot(os.path.join(OUT, 'dash-new-dark.png'))
    print('saved dash-new-dark.png')
finally:
    drv.quit()
print('DONE')
