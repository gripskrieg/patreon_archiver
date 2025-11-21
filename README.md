# Patreon Archiver

A Python tool to archive YouTube links (both direct and embedded) from a Patreon creator's post history. This tool is designed to help users back up content from creators who might be shutting down their Patreon pages or moving platforms.

## Features

- **Comprehensive Extraction**: Scrapes both direct YouTube links in post text and embedded YouTube videos in iframes.
- **Automated Navigation**: Handles Patreon's infinite scroll/pagination automatically to fetch the entire post history.
- **Organized Output**: Sorts and saves links into text files categorized by year (e.g., `links_2023.txt`, `links_2024.txt`).
- **Browser-Based**: Uses Playwright to allow you to log in securely via your own browser, bypassing complex API authentication hurdles.

## Prerequisites

- **Python 3.7+**
- **Playwright** (for browser automation)

## Installation

1.  **Clone the repository** (or download the files):
    ```bash
    git clone <repository-url>
    cd patreon_archiver
    ```

2.  **Install Python dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

3.  **Install Playwright browsers**:
    ```bash
    playwright install
    ```

## Usage

1.  **Run the script**:
    ```bash
    python archive_patreon.py
    ```

2.  **Log in**:
    - A Chromium browser window will open.
    - Log in to your Patreon account in this window.

3.  **Navigate**:
    - Go to the Patreon page of the creator you want to archive (e.g., `https://www.patreon.com/some_creator`).
    - Wait for the page to load.

4.  **Wait for Detection**:
    - The script monitors network traffic to detect the unique "Campaign ID" for that creator.
    - Once detected, you will see a message in your terminal: `>>> Detected Campaign ID: ...`.

5.  **Archive**:
    - The script will automatically fetch all posts from the API.
    - You can minimize the browser window while it works.
    - Progress will be displayed in the terminal.

## Output

All found links will be saved in the `archived_links` directory, organized by year:

```
patreon_archiver/
├── archived_links/
│   ├── links_2020.txt
│   ├── links_2021.txt
│   └── ...
├── archive_patreon.py
├── requirements.txt
└── README.md
```

## Disclaimer

This tool is for personal archiving purposes only. Please respect the terms of service of Patreon and the content creators. Do not redistribute archived content without permission.
