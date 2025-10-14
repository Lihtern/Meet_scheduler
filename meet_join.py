from __future__ import annotations
import time
from datetime import datetime
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from chrome_utils import start_chrome_with_profile
from constants import PAGE_TIMEOUT, DEFAULT_PROFILE_DIR_NAME

def try_disable_media_and_join(driver):
    joined = False
    camera_labels = ["Turn off camera", "Выключить камеру", "Выкл. камеру", "Camera", "Вимкнути камеру"]
    mic_labels = ["Turn off microphone", "Выключить микрофон", "Выкл. микрофон", "Microphone", "Вимкнути мікрофон"]
    try:
        for lbl in camera_labels:
            for b in driver.find_elements(By.CSS_SELECTOR, f'button[aria-label*="{lbl}"]'):
                try: b.click()
                except Exception: pass
        for lbl in mic_labels:
            for b in driver.find_elements(By.CSS_SELECTOR, f'button[aria-label*="{lbl}"]'):
                try: b.click()
                except Exception: pass
    except Exception:
        pass
    join_texts = ["Join now","Ask to join","Приєднатися зараз","Присоединиться сейчас","Присоединиться к встрече","Приєднатись зараз"]
    for text in join_texts:
        try:
            xpath = f"//span[contains(text(), '{text}')]/ancestor::button"
            elems = driver.find_elements(By.XPATH, xpath)
            for e in elems:
                try:
                    e.click(); joined = True; break
                except Exception:
                    pass
            if joined: break
        except Exception:
            pass
    if not joined:
        try:
            btns = driver.find_elements(By.CSS_SELECTOR, 'button[aria-label*="Join now"], button[aria-label*="Присоединиться"], button[aria-label*="Приєднатися"]')
            for b in btns:
                try:
                    b.click(); joined = True; break
                except Exception:
                    pass
        except Exception:
            pass
    return joined

def join_meet_task(url, duration_seconds, settings, headless=False):
    if not url: return
    udata = (settings or {}).get("chrome_user_data_dir", "")
    prof = (settings or {}).get("chrome_profile_dir", DEFAULT_PROFILE_DIR_NAME)
    try:
        driver = start_chrome_with_profile(udata, prof, headless=headless)
    except Exception as e:
        print("Failed to start Chrome:", e); return
    try:
        driver.get(url)
        time.sleep(3)
        try:
            WebDriverWait(driver, PAGE_TIMEOUT).until(lambda d: 'meet.google' in d.current_url or 'accounts.google' in d.current_url)
        except Exception:
            pass
        joined = try_disable_media_and_join(driver)
        if joined:
            print(f"[{datetime.now()}] Clicked Join")
        else:
            print(f"[{datetime.now()}] Couldn't auto-join; manual intervention may be needed")
        time.sleep(duration_seconds)
    except Exception as e:
        print("Error in join_meet_task:", e)
    finally:
        try: driver.quit()
        except Exception: pass
        print(f"[{datetime.now()}] Finished {url}")
