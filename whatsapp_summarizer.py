import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from transformers import pipeline

# Step 1: Open WhatsApp Web and login

def login_whatsapp():
    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()))
    driver.get('https://web.whatsapp.com')
    print("Scan the QR code to log in to WhatsApp Web.")
    # Wait for user to scan QR code
    while True:
        try:
            driver.find_element(By.CSS_SELECTOR, 'canvas[aria-label="Scan me!"]')
            time.sleep(2)
        except:
            break
    print("Logged in!")
    return driver

# Step 2: Scrape messages from a specific chat

def get_chat_messages(driver, chat_name):
    # Wait for the search box to be present
    wait = WebDriverWait(driver, 30)
    try:
        search_box = wait.until(
            EC.presence_of_element_located((By.XPATH, '//div[@contenteditable="true"][@role="textbox"]'))
        )
    except Exception:
        search_box = wait.until(
            EC.presence_of_element_located((By.CSS_SELECTOR, 'div[contenteditable="true"][data-tab]'))
        )
    search_box.clear()
    search_box.send_keys(chat_name)
    time.sleep(2)
    chat = wait.until(
        EC.element_to_be_clickable((By.XPATH, f'//span[@title="{chat_name}"]'))
    )
    chat.click()
    time.sleep(2)

    # Auto-scroll up to load more messages
    chat_panel = None
    panel_selectors = [
        # Try common WhatsApp Web chat panel selectors (update as needed)
        (By.CSS_SELECTOR, 'div[tabindex="-1"][role="region"]'),
        (By.CSS_SELECTOR, 'div[aria-label][tabindex="-1"]'),
        (By.CSS_SELECTOR, 'div[role="region"]'),
        (By.XPATH, '//div[@tabindex="-1" and @role="region"]'),
        (By.XPATH, '//div[@role="region" and @aria-label]'),
    ]
    for by, selector in panel_selectors:
        try:
            chat_panel = driver.find_element(by, selector)
            break
        except Exception:
            continue
    if not chat_panel:
        print("Could not find the chat panel for scrolling. Please inspect WhatsApp Web and update the selector if needed.")
        messages = driver.find_elements(By.CSS_SELECTOR, 'span.x1iyjqo2.x6ikm8r.x10wlt62.x1n2onr6.xlyipyv.xuxw1ft.x1rg5ohu._ao3e')
        chat_text = [msg.text for msg in messages if msg.text.strip()]
        return " ".join(chat_text)
    for _ in range(20):  # Adjust the range for more/less scrolling
        driver.execute_script("arguments[0].scrollTop = 0;", chat_panel)
        time.sleep(0.7)

    # Updated selector for WhatsApp message text as of August 2025
    messages = driver.find_elements(By.CSS_SELECTOR, 'span.x1iyjqo2.x6ikm8r.x10wlt62.x1n2onr6.xlyipyv.xuxw1ft.x1rg5ohu._ao3e')
    chat_text = [msg.text for msg in messages if msg.text.strip()]
    return " ".join(chat_text)

# Step 3: Summarize the chat

def summarize_text(text):
    summarizer = pipeline('summarization', model='facebook/bart-large-cnn')
    # Split text into chunks if too long for model
    max_chunk = 900  # BART can handle up to 1024 tokens, keep some margin
    sentences = text.split('. ')
    current_chunk = ''
    chunks = []
    for sentence in sentences:
        if len(current_chunk) + len(sentence) + 1 <= max_chunk:
            current_chunk += sentence + '. '
        else:
            chunks.append(current_chunk.strip())
            current_chunk = sentence + '. '
    if current_chunk:
        chunks.append(current_chunk.strip())

    all_summaries = []
    for chunk in chunks:
        summary = summarizer(chunk, max_length=summary_max_length, min_length=summary_min_length, do_sample=False)
        all_summaries.append(summary[0]['summary_text'])
    # If there are multiple summaries, summarize them again
    if len(all_summaries) > 1:
        final_summary = summarizer(' '.join(all_summaries), max_length=summary_max_length, min_length=summary_min_length, do_sample=False)
        return final_summary[0]['summary_text']
    return all_summaries[0]

if __name__ == "__main__":
    chat_name = input("Enter the chat name to summarize: ")
    try:
        summary_min_length = int(input("Enter minimum summary length (default 30): ") or 30)
        summary_max_length = int(input("Enter maximum summary length (default 100): ") or 100)
    except ValueError:
        summary_min_length = 30
        summary_max_length = 100
    driver = login_whatsapp()
    time.sleep(10)  # Wait for chats to load
    chat_text = get_chat_messages(driver, chat_name)
    print("\nFull chat text scraped:\n")
    print(chat_text)
    print("\nSummarizing...\n")
    summary = summarize_text(chat_text)
    print("Summary:\n", summary)
    # Save summary to file
    with open(f"summary_{chat_name.replace(' ', '_')}.txt", "w", encoding="utf-8") as f:
        f.write(summary)
    print(f"\nSummary saved to summary_{chat_name.replace(' ', '_')}.txt")
    driver.quit()


