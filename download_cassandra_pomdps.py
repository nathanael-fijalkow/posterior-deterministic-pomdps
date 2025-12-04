#!/usr/bin/env python3
"""
Download POMDP examples from https://pomdp.org/examples/
and save them to the examples/cassandra directory.
"""

import os
import sys
import requests
from pathlib import Path
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse


def download_pomdps(output_dir='examples/cassandra'):
    """
    Download all POMDP files from the POMDP.org examples page.
    
    Args:
        output_dir: Directory to save the downloaded files
    """
    base_url = 'https://pomdp.org/examples/'
    
    # Create output directory if it doesn't exist
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    print(f"Downloading POMDP files from {base_url}")
    print(f"Saving to: {output_path.absolute()}\n")
    
    # Set up headers to avoid being blocked
    headers = {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    }
    
    # Fetch the main page
    try:
        response = requests.get(base_url, headers=headers, timeout=10)
        response.raise_for_status()
    except requests.RequestException as e:
        print(f"Error fetching page: {e}")
        return False
    
    # Parse HTML
    soup = BeautifulSoup(response.text, 'html.parser')
    
    # Find all links to .pomdp files
    pomdp_links = []
    for link in soup.find_all('a', href=True):
        href = link['href']
        if href.endswith('.pomdp') or href.endswith('.POMDP'):
            full_url = urljoin(base_url, href)
            pomdp_links.append(full_url)
    
    if not pomdp_links:
        print("No .pomdp files found on the page.")
        return False
    
    print(f"Found {len(pomdp_links)} POMDP files\n")
    
    # Download each file
    success_count = 0
    failed_count = 0
    
    for url in pomdp_links:
        # Extract filename from URL
        filename = Path(urlparse(url).path).name
        output_file = output_path / filename
        
        try:
            print(f"Downloading {filename}... ", end='', flush=True)
            file_response = requests.get(url, headers=headers, timeout=30)
            file_response.raise_for_status()
            
            # Save file
            with open(output_file, 'wb') as f:
                f.write(file_response.content)
            
            print(f"✓ ({len(file_response.content)} bytes)")
            success_count += 1
            
        except requests.RequestException as e:
            print(f"✗ Error: {e}")
            failed_count += 1
        except IOError as e:
            print(f"✗ Error saving file: {e}")
            failed_count += 1
    
    # Summary
    print("\n" + "="*60)
    print(f"Download Summary:")
    print(f"  Successfully downloaded: {success_count}")
    print(f"  Failed: {failed_count}")
    print(f"  Total: {len(pomdp_links)}")
    print(f"\nFiles saved to: {output_path.absolute()}")
    
    return success_count > 0


if __name__ == '__main__':
    # Check if requests and beautifulsoup4 are available
    import requests
    from bs4 import BeautifulSoup
    
    success = download_pomdps()
    sys.exit(0 if success else 1)
