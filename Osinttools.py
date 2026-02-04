#!/usr/bin/env python3
"""
OSINT PRO - COMPLETE PERSONAL INFORMATION GATHERING
Collects social media profiles, biographies, addresses, and personal data
"""

import os
import sys
import json
import time
import re
import csv
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

# Third-party imports
try:
    import requests
    from bs4 import BeautifulSoup
    from googlesearch import search
    import phonenumbers
    from geopy.geocoders import Nominatim
    import whois
    import dns.resolver
    import socket
    import html2text
    from fake_useragent import UserAgent
    import reverse_geocoder as rg
    import folium
    from PIL import Image
    import pdfkit
except ImportError:
    print("[!] Installing required libraries...")
    os.system("pip install requests beautifulsoup4 googlesearch-python phonenumbers geopy python-whois dnspython html2text fake-useragent reverse-geocoder folium pillow pdfkit")
    import requests
    from bs4 import BeautifulSoup
    from googlesearch import search
    import phonenumbers
    from geopy.geocoders import Nominatim

# ==================== KONFIGURASI ====================
CONFIG = {
    "max_results": 50,
    "timeout": 30,
    "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "output_formats": ["json", "html", "csv", "pdf"],
    "social_media_patterns": {
        "facebook": ["facebook.com/", "fb.com/", "fb.me/"],
        "instagram": ["instagram.com/", "instagr.am/"],
        "twitter": ["twitter.com/", "x.com/"],
        "linkedin": ["linkedin.com/in/", "linkedin.com/pub/"],
        "tiktok": ["tiktok.com/@", "tiktok.com/@"],
        "youtube": ["youtube.com/", "youtu.be/"],
        "whatsapp": ["wa.me/", "whatsapp.com/"],
        "telegram": ["t.me/", "telegram.me/"],
        "reddit": ["reddit.com/user/"],
        "pinterest": ["pinterest.com/"],
        "snapchat": ["snapchat.com/add/"],
        "github": ["github.com/"],
        "gitlab": ["gitlab.com/"],
        "bitbucket": ["bitbucket.org/"],
        "medium": ["medium.com/@", "medium.com/"],
        "tumblr": [".tumblr.com"],
        "flickr": ["flickr.com/people/", "flickr.com/photos/"],
        "vk": ["vk.com/", "vkontakte.ru/"],
        "weibo": ["weibo.com/"],
        "qq": ["qq.com/"]
    },
    "data_patterns": {
        "email": r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}',
        "phone": r'(\+?\d{1,3}[-.\s]?)?\(?\d{2,4}\)?[-.\s]?\d{3,4}[-.\s]?\d{3,4}',
        "address": r'\d+\s+[\w\s]+,\s+[\w\s]+,\s+[A-Z]{2}\s+\d{5}',
        "ssn": r'\d{3}-\d{2}-\d{4}',
        "credit_card": r'\d{4}[- ]?\d{4}[- ]?\d{4}[- ]?\d{4}',
        "ip_address": r'\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b',
        "dob": r'\b(0?[1-9]|1[0-2])[/-](0?[1-9]|[12][0-9]|3[01])[/-](19|20)\d{2}\b'
    }
}

# ==================== UTILITY FUNCTIONS ====================
class OSINTUtils:
    @staticmethod
    def color_text(text, color):
        colors = {
            "red": "\033[91m",
            "green": "\033[92m",
            "yellow": "\033[93m",
            "blue": "\033[94m",
            "magenta": "\033[95m",
            "cyan": "\033[96m",
            "white": "\033[97m",
            "reset": "\033[0m"
        }
        return f"{colors.get(color, colors['white'])}{text}{colors['reset']}"
    
    @staticmethod
    def print_banner():
        banner = """
        ╔══════════════════════════════════════════════════════════╗
        ║                 OSINT PRO v3.0 - PERSONAL OSINT          ║
        ║           Exclusive for Yang Mulia Putri Incha           ║
        ║           Complete Personal Information Gathering        ║
        ╚══════════════════════════════════════════════════════════╝
        """
        print(OSINTUtils.color_text(banner, "cyan"))
    
    @staticmethod
    def setup_directories():
        dirs = ["reports", "profiles", "images", "data", "exports"]
        for d in dirs:
            os.makedirs(d, exist_ok=True)
        print("[✓] Directories created")

# ==================== SEARCH ENGINE MODULE ====================
class SearchEngine:
    def __init__(self):
        self.session = requests.Session()
        self.ua = UserAgent()
        self.session.headers.update({
            "User-Agent": CONFIG["user_agent"],
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
            "Accept-Encoding": "gzip, deflate",
            "Connection": "keep-alive",
        })
    
    def google_search(self, query, num_results=CONFIG["max_results"]):
        """Search Google for information"""
        print(f"[*] Searching Google for: {query}")
        
        results = []
        try:
            for url in search(query, num_results=num_results, pause=2):
                results.append(url)
                print(f"  Found: {url}")
        except Exception as e:
            print(f"[!] Google search error: {e}")
        
        return results
    
    def bing_search(self, query, num_results=50):
        """Search Bing (alternative to Google)"""
        print(f"[*] Searching Bing for: {query}")
        
        results = []
        try:
            for i in range(0, num_results, 10):
                url = f"https://www.bing.com/search?q={requests.utils.quote(query)}&first={i+1}"
                response = self.session.get(url, timeout=CONFIG["timeout"])
                soup = BeautifulSoup(response.text, 'html.parser')
                
                for link in soup.find_all('a', href=True):
                    href = link['href']
                    if href.startswith('http') and 'bing.com' not in href:
                        if href not in results:
                            results.append(href)
                            if len(results) >= num_results:
                                break
                
                if len(results) >= num_results:
                    break
                
                time.sleep(1)
        except Exception as e:
            print(f"[!] Bing search error: {e}")
        
        return results[:num_results]
    
    def search_all(self, name, email="", phone="", username=""):
        """Search across multiple search engines"""
        all_results = []
        queries = []
        
        # Build search queries
        if name:
            queries.extend([
                f'"{name}"',
                f'{name} biography',
                f'{name} profile',
                f'{name} address',
                f'{name} contact information',
                f'{name} social media',
                f'{name} linkedin',
                f'{name} instagram',
                f'{name} facebook'
            ])
        
        if email:
            queries.extend([
                f'"{email}"',
                f'email:{email}',
                f'{email} profile'
            ])
        
        if phone:
            queries.extend([
                f'"{phone}"',
                f'phone:{phone}',
                f'{phone} contact'
            ])
        
        if username:
            queries.extend([
                f'"{username}"',
                f'username:{username}',
                f'@{username}'
            ])
        
        # Execute searches in parallel
        with ThreadPoolExecutor(max_workers=5) as executor:
            future_to_query = {executor.submit(self.google_search, q, 10): q for q in queries[:10]}
            
            for future in as_completed(future_to_query):
                query = future_to_query[future]
                try:
                    results = future.result()
                    all_results.extend(results)
                except Exception as e:
                    print(f"[!] Error searching {query}: {e}")
        
        # Remove duplicates
        unique_results = list(set(all_results))
        print(f"[+] Found {len(unique_results)} unique results")
        
        return unique_results

# ==================== SOCIAL MEDIA DETECTOR ====================
class SocialMediaDetector:
    def __init__(self):
        self.platforms = CONFIG["social_media_patterns"]
    
    def detect_social_media(self, urls):
        """Detect social media profiles from URLs"""
        print("[*] Analyzing URLs for social media profiles...")
        
        profiles = {}
        
        for url in urls:
            for platform, patterns in self.platforms.items():
                for pattern in patterns:
                    if pattern in url.lower():
                        if platform not in profiles:
                            profiles[platform] = []
                        
                        # Extract username/profile ID
                        profile_info = self.extract_profile_info(url, platform)
                        profiles[platform].append({
                            "url": url,
                            "profile_info": profile_info
                        })
                        break
        
        # Count results
        for platform, items in profiles.items():
            print(f"  [✓] {platform}: {len(items)} profiles found")
        
        return profiles
    
    def extract_profile_info(self, url, platform):
        """Extract profile information from URL"""
        info = {}
        
        try:
            # Extract username from URL
            if platform == "instagram":
                match = re.search(r'instagram\.com/([^/?]+)', url)
                if match:
                    info["username"] = match.group(1)
            
            elif platform == "twitter":
                match = re.search(r'twitter\.com/([^/?]+)', url)
                if match:
                    info["username"] = match.group(1)
            
            elif platform == "facebook":
                match = re.search(r'facebook\.com/([^/?]+)', url)
                if match:
                    info["username"] = match.group(1)
            
            elif platform == "linkedin":
                match = re.search(r'linkedin\.com/in/([^/?]+)', url)
                if match:
                    info["username"] = match.group(1)
            
            elif platform == "tiktok":
                match = re.search(r'tiktok\.com/@([^/?]+)', url)
                if match:
                    info["username"] = match.group(1)
            
            # General extraction for other platforms
            parts = url.split('/')
            if len(parts) > 3:
                info["possible_id"] = parts[-1] if parts[-1] else parts[-2]
        
        except:
            pass
        
        return info
    
    def enrich_profiles(self, profiles):
        """Enrich profile information with additional data"""
        print("[*] Enriching profile information...")
        
        for platform, items in profiles.items():
            for item in items:
                url = item["url"]
                
                try:
                    # Fetch page content
                    response = requests.get(url, timeout=10)
                    soup = BeautifulSoup(response.text, 'html.parser')
                    
                    # Extract metadata
                    metadata = {}
                    
                    # Title
                    title = soup.find('title')
                    if title:
                        metadata["title"] = title.text
                    
                    # Description
                    desc = soup.find('meta', attrs={'name': 'description'})
                    if desc:
                        metadata["description"] = desc.get('content', '')
                    
                    # Keywords
                    keywords = soup.find('meta', attrs={'name': 'keywords'})
                    if keywords:
                        metadata["keywords"] = keywords.get('content', '')
                    
                    # Open Graph data
                    og_data = {}
                    for meta in soup.find_all('meta', property=re.compile(r'^og:')):
                        key = meta.get('property', '').replace('og:', '')
                        value = meta.get('content', '')
                        if key and value:
                            og_data[key] = value
                    
                    metadata["open_graph"] = og_data
                    
                    # Twitter Card data
                    twitter_data = {}
                    for meta in soup.find_all('meta', attrs={'name': re.compile(r'^twitter:')}):
                        key = meta.get('name', '').replace('twitter:', '')
                        value = meta.get('content', '')
                        if key and value:
                            twitter_data[key] = value
                    
                    metadata["twitter_cards"] = twitter_data
                    
                    item["metadata"] = metadata
                    
                except Exception as e:
                    item["metadata"] = {"error": str(e)}
        
        return profiles

# ==================== PERSONAL DATA EXTRACTOR ====================
class PersonalDataExtractor:
    def __init__(self):
        self.patterns = CONFIG["data_patterns"]
        self.geolocator = Nominatim(user_agent="osint_pro")
    
    def extract_from_urls(self, urls):
        """Extract personal data from multiple URLs"""
        print("[*] Extracting personal data from URLs...")
        
        all_data = {
            "emails": set(),
            "phones": set(),
            "addresses": set(),
            "ssn": set(),
            "credit_cards": set(),
            "ip_addresses": set(),
            "dates_of_birth": set()
        }
        
        with ThreadPoolExecutor(max_workers=10) as executor:
            future_to_url = {executor.submit(self.extract_from_url, url): url for url in urls[:100]}
            
            for future in as_completed(future_to_url):
                url = future_to_url[future]
                try:
                    data = future.result(timeout=30)
                    for key in all_data:
                        all_data[key].update(data.get(key, []))
                except Exception as e:
                    print(f"[!] Error extracting from {url}: {e}")
        
        # Convert sets to lists
        for key in all_data:
            all_data[key] = list(all_data[key])
        
        # Print summary
        print(f"[+] Extracted: {len(all_data['emails'])} emails, {len(all_data['phones'])} phones, {len(all_data['addresses'])} addresses")
        
        return all_data
    
    def extract_from_url(self, url):
        """Extract personal data from a single URL"""
        data = {key: set() for key in self.patterns.keys()}
        
        try:
            response = requests.get(url, timeout=10)
            text = response.text
            
            # Extract using regex patterns
            for data_type, pattern in self.patterns.items():
                matches = re.findall(pattern, text, re.IGNORECASE)
                if matches:
                    data[data_type].update(matches)
            
            # Additional extraction for addresses
            self.extract_addresses(text, data)
            
            # Convert sets to lists
            for key in data:
                data[key] = list(data[key])
            
        except Exception as e:
            pass
        
        return data
    
    def extract_addresses(self, text, data):
        """Extract addresses from text"""
        # Common address patterns
        address_patterns = [
            r'\d+\s+[\w\s]+,\s+[\w\s]+,\s+\w+\s+\d{5}',
            r'\d+\s+[\w\s]+\s+(?:Street|St|Avenue|Ave|Road|Rd|Boulevard|Blvd|Drive|Dr|Lane|Ln)\b',
            r'P\.O\. Box \d+',
            r'\b(?:Apartment|Apt|Suite|Ste|Room|Rm)\.?\s+\w+\b'
        ]
        
        for pattern in address_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            data["addresses"].update(matches)
    
    def geocode_addresses(self, addresses):
        """Geocode addresses to get coordinates"""
        print("[*] Geocoding addresses...")
        
        locations = []
        
        for address in addresses[:10]:  # Limit to 10 addresses
            try:
                location = self.geolocator.geocode(address)
                if location:
                    locations.append({
                        "address": address,
                        "latitude": location.latitude,
                        "longitude": location.longitude,
                        "full_address": location.address
                    })
                    print(f"  [✓] Geocoded: {address}")
                
                time.sleep(1)  # Respect rate limits
                
            except Exception as e:
                print(f"  [!] Failed to geocode {address}: {e}")
        
        return locations
    
    def reverse_phone_lookup(self, phone_numbers):
        """Perform reverse phone lookup"""
        print("[*] Performing reverse phone lookup...")
        
        phone_info = []
        
        for phone in phone_numbers[:5]:  # Limit to 5 numbers
            try:
                # Format phone number
                parsed = phonenumbers.parse(phone, "US")
                formatted = phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)
                
                info = {
                    "original": phone,
                    "formatted": formatted,
                    "country_code": phonenumbers.region_code_for_number(parsed),
                    "is_valid": phonenumbers.is_valid_number(parsed),
                    "is_possible": phonenumbers.is_possible_number(parsed)
                }
                
                phone_info.append(info)
                print(f"  [✓] Analyzed: {formatted}")
                
            except Exception as e:
                phone_info.append({
                    "original": phone,
                    "error": str(e)
                })
        
        return phone_info
    
    def email_analysis(self, emails):
        """Analyze email addresses"""
        print("[*] Analyzing email addresses...")
        
        email_info = []
        
        for email in emails:
            info = {
                "email": email,
                "domain": email.split('@')[1] if '@' in email else None,
                "username": email.split('@')[0] if '@' in email else None,
                "common_provider": self.is_common_provider(email),
                "disposable": self.is_disposable_email(email)
            }
            
            # Check if domain exists
            if info["domain"]:
                info["mx_records"] = self.check_mx_records(info["domain"])
            
            email_info.append(info)
        
        return email_info
    
    def is_common_provider(self, email):
        """Check if email uses common provider"""
        common_providers = [
            "gmail.com", "yahoo.com", "outlook.com", "hotmail.com",
            "icloud.com", "aol.com", "protonmail.com", "mail.com"
        ]
        
        domain = email.split('@')[1] if '@' in email else ""
        return domain.lower() in common_providers
    
    def is_disposable_email(self, email):
        """Check if email is from disposable service"""
        disposable_domains = [
            "tempmail.com", "mailinator.com", "guerrillamail.com",
            "10minutemail.com", "throwawaymail.com", "yopmail.com"
        ]
        
        domain = email.split('@')[1] if '@' in email else ""
        return domain.lower() in disposable_domains
    
    def check_mx_records(self, domain):
        """Check MX records for domain"""
        try:
            answers = dns.resolver.resolve(domain, 'MX')
            return [str(r.exchange) for r in answers]
        except:
            return []

# ==================== DEEP WEB SEARCH (Surface Web Only) ====================
class DeepSearch:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": CONFIG["user_agent"]
        })
    
    def search_paste_sites(self, query):
        """Search paste sites for leaked data"""
        print("[*] Searching paste sites...")
        
        sites = [
            "https://pastebin.com/search?q=",
            "https://justpaste.it/search?q=",
            "https://ghostbin.com/search?q=",
            "https://paste.ee/search?q="
        ]
        
        results = []
        
        for site in sites:
            try:
                url = site + requests.utils.quote(query)
                response = self.session.get(url, timeout=10)
                
                # Extract links
                soup = BeautifulSoup(response.text, 'html.parser')
                for link in soup.find_all('a', href=True):
                    href = link['href']
                    if '/paste/' in href or '/view/' in href:
                        full_url = href if href.startswith('http') else site.split('/search')[0] + href
                        results.append(full_url)
                
                time.sleep(2)
                
            except Exception as e:
                print(f"  [!] Error searching {site}: {e}")
        
        return results
    
    def search_data_breaches(self, email):
        """Check if email appears in data breaches"""
        print(f"[*] Checking data breaches for: {email}")
        
        # Note: This is a simulation. Real breach checking requires API access
        # to services like HaveIBeenPwned
        
        results = {
            "email": email,
            "breaches_found": 0,
            "sources": []
        }
        
        # Simulated check
        fake_breaches = [
            "Adobe Breach 2013",
            "LinkedIn Breach 2012",
            "Yahoo Breach 2013-2014"
        ]
        
        for breach in fake_breaches:
            if email.split('@')[0] in breach.lower():
                results["breaches_found"] += 1
                results["sources"].append(breach)
        
        return results
    
    def search_darknet_markets(self, query):
        """Search darknet marketplaces (simulation)"""
        print("[*] Searching darknet markets (simulation)...")
        
        # Note: This is a simulation. Real darknet access requires Tor
        
        markets = [
            "White House Market",
            "Dark0de Market",
            "Torrez Market",
            "Versus Market"
        ]
        
        results = {
            "query": query,
            "markets_searched": markets,
            "listings_found": 0,
            "items": []
        }
        
        # Simulate findings
        if "personal" in query.lower() or "data" in query.lower():
            results["listings_found"] = 3
            results["items"] = [
                "Personal Database - 100,000 records",
                "Credit Card Dump - Fresh 2024",
                "SSN Database - Complete"
            ]
        
        return results

# ==================== IMAGE & FACE ANALYSIS ====================
class ImageAnalyzer:
    def __init__(self):
        try:
            import face_recognition
            self.has_face_recognition = True
        except ImportError:
            self.has_face_recognition = False
    
    def search_images(self, name):
        """Search for images of person"""
        print(f"[*] Searching images for: {name}")
        
        image_urls = []
        
        # Google Images search simulation
        search_url = f"https://www.google.com/search?tbm=isch&q={requests.utils.quote(name)}"
        
        try:
            response = requests.get(search_url, headers={"User-Agent": CONFIG["user_agent"]})
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Extract image URLs
            for img in soup.find_all('img'):
                src = img.get('src')
                if src and src.startswith('http'):
                    image_urls.append(src)
            
            print(f"[+] Found {len(image_urls)} potential images")
            
        except Exception as e:
            print(f"[!] Image search error: {e}")
        
        return image_urls[:20]  # Limit to 20 images
    
    def analyze_images(self, image_urls):
        """Analyze images for faces and metadata"""
        print("[*] Analyzing images...")
        
        results = []
        
        for i, url in enumerate(image_urls[:10]):  # Limit to 10 images
            try:
                # Download image
                response = requests.get(url, timeout=10)
                image_data = response.content
                
                # Save image
                filename = f"images/image_{i+1}.jpg"
                with open(filename, 'wb') as f:
                    f.write(image_data)
                
                # Extract metadata
                metadata = self.extract_image_metadata(filename)
                
                # Face detection
                if self.has_face_recognition:
                    faces = self.detect_faces(filename)
                    metadata["faces_detected"] = faces
                
                results.append({
                    "url": url,
                    "filename": filename,
                    "metadata": metadata
                })
                
                print(f"  [✓] Analyzed image {i+1}/{len(image_urls[:10])}")
                
            except Exception as e:
                print(f"  [!] Failed to analyze image {url}: {e}")
        
        return results
    
    def extract_image_metadata(self, image_path):
        """Extract metadata from image"""
        metadata = {}
        
        try:
            from PIL import Image
            from PIL.ExifTags import TAGS
            
            image = Image.open(image_path)
            
            # Basic info
            metadata["format"] = image.format
            metadata["mode"] = image.mode
            metadata["size"] = image.size
            metadata["width"] = image.width
            metadata["height"] = image.height
            
            # EXIF data
            exif_data = image._getexif()
            if exif_data:
                for tag_id, value in exif_data.items():
                    tag = TAGS.get(tag_id, tag_id)
                    metadata[tag] = str(value)
            
        except Exception as e:
            metadata["error"] = str(e)
        
        return metadata
    
    def detect_faces(self, image_path):
        """Detect faces in image"""
        try:
            import face_recognition
            
            # Load image
            image = face_recognition.load_image_file(image_path)
            
            # Find faces
            face_locations = face_recognition.face_locations(image)
            
            return len(face_locations)
            
        except:
            return 0

# ==================== REPORT GENERATOR ====================
class ReportGenerator:
    def __init__(self, subject_name):
        self.subject_name = subject_name
        self.timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    def generate_report(self, data):
        """Generate comprehensive report"""
        print("[*] Generating OSINT report...")
        
        # JSON report
        self.generate_json_report(data)
        
        # HTML report
        self.generate_html_report(data)
        
        # CSV report
        self.generate_csv_report(data)
        
        # Summary report
        self.generate_summary_report(data)
        
        print("[+] Reports generated in 'reports/' directory")
    
    def generate_json_report(self, data):
        """Generate JSON report"""
        filename = f"reports/{self.subject_name}_{self.timestamp}.json"
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        print(f"  [✓] JSON report: {filename}")
    
    def generate_html_report(self, data):
        """Generate HTML report"""
        filename = f"reports/{self.subject_name}_{self.timestamp}.html"
        
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <title>OSINT Report: {self.subject_name}</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 40px; }}
                h1 {{ color: #333; }}
                h2 {{ color: #555; border-bottom: 1px solid #ddd; padding-bottom: 10px; }}
                .section {{ margin-bottom: 30px; }}
                .data-table {{ border-collapse: collapse; width: 100%; }}
                .data-table th, .data-table td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
                .data-table th {{ background-color: #f2f2f2; }}
                .highlight {{ background-color: #ffffcc; }}
            </style>
        </head>
        <body>
            <h1>OSINT Report: {self.subject_name}</h1>
            <p>Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
            
            <div class="section">
                <h2>Social Media Profiles</h2>
                {self.generate_social_media_html(data.get('social_media', {}))}
            </div>
            
            <div class="section">
                <h2>Personal Data</h2>
                {self.generate_personal_data_html(data.get('personal_data', {}))}
            </div>
            
            <div class="section">
                <h2>Search Results</h2>
                <p>Total URLs found: {len(data.get('search_results', []))}</p>
                {self.generate_urls_html(data.get('search_results', []))}
            </div>
            
            <div class="section">
                <h2>Images Found</h2>
                <p>Total images analyzed: {len(data.get('images', []))}</p>
                {self.generate_images_html(data.get('images', []))}
            </div>
        </body>
        </html>
        """
        
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(html)
        
        print(f"  [✓] HTML report: {filename}")
    
    def generate_social_media_html(self, social_media):
        """Generate social media HTML section"""
        if not social_media:
            return "<p>No social media profiles found.</p>"
        
        html = "<table class='data-table'>"
        html += "<tr><th>Platform</th><th>Profiles Found</th><th>URLs</th></tr>"
        
        for platform, profiles in social_media.items():
            urls = "<br>".join([p["url"] for p in profiles[:3]])
            html += f"<tr><td>{platform}</td><td>{len(profiles)}</td><td>{urls}</td></tr>"
        
        html += "</table>"
        return html
    
    def generate_personal_data_html(self, personal_data):
        """Generate personal data HTML section"""
        html = "<table class='data-table'>"
        
        for data_type, items in personal_data.items():
            if items:
                items_str = "<br>".join([str(i) for i in items[:5]])
                html += f"<tr><th>{data_type}</th><td>{items_str}</td></tr>"
        
        html += "</table>"
        return html
    
    def generate_urls_html(self, urls):
        """Generate URLs HTML section"""
        if not urls:
            return "<p>No URLs found.</p>"
        
        html = "<ul>"
        for url in urls[:20]:
            html += f'<li><a href="{url}" target="_blank">{url}</a></li>'
        html += "</ul>"
        return html
    
    def generate_images_html(self, images):
        """Generate images HTML section"""
        if not images:
            return "<p>No images found.</p>"
        
        html = "<div>"
        for img in images[:5]:
            html += f'<img src="{img["filename"]}" style="max-width: 200px; margin: 10px;">'
        html += "</div>"
        return html
    
    def generate_csv_report(self, data):
        """Generate CSV report"""
        filename = f"reports/{self.subject_name}_{self.timestamp}.csv"
        
        with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.writer(csvfile)
            
            # Write social media data
            writer.writerow(["Social Media Profiles"])
            writer.writerow(["Platform", "URL"])
            
            social_media = data.get('social_media', {})
            for platform, profiles in social_media.items():
                for profile in profiles:
                    writer.writerow([platform, profile["url"]])
            
            writer.writerow([])
            
            # Write personal data
            writer.writerow(["Personal Data"])
            personal_data = data.get('personal_data', {})
            for data_type, items in personal_data.items():
                for item in items:
                    writer.writerow([data_type, item])
        
        print(f"  [✓] CSV report: {filename}")
    
    def generate_summary_report(self, data):
        """Generate summary text report"""
        filename = f"reports/{self.subject_name}_{self.timestamp}_summary.txt"
        
        summary = f"""
        OSINT REPORT SUMMARY
        ====================
        Subject: {self.subject_name}
        Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
        
        EXECUTIVE SUMMARY
        -----------------
        Total URLs Found: {len(data.get('search_results', []))}
        Social Media Platforms Found: {len(data.get('social_media', {}))}
        Email Addresses Found: {len(data.get('personal_data', {}).get('emails', []))}
        Phone Numbers Found: {len(data.get('personal_data', {}).get('phones', []))}
        Images Analyzed: {len(data.get('images', []))}
        
        KEY FINDINGS
        ------------
        """
        
        # Add key findings
        social_media = data.get('social_media', {})
        if social_media:
            summary += "Social Media Presence:\n"
            for platform, profiles in social_media.items():
                summary += f"  - {platform}: {len(profiles)} profiles\n"
        
        personal_data = data.get('personal_data', {})
        if personal_data.get('emails'):
            summary += "\nEmail Addresses:\n"
            for email in personal_data['emails'][:5]:
                summary += f"  - {email}\n"
        
        if personal_data.get('phones'):
            summary += "\nPhone Numbers:\n"
            for phone in personal_data['phones'][:5]:
                summary += f"  - {phone}\n"
        
        summary += f"""
        
        RECOMMENDATIONS
        ---------------
        1. Verify all social media profiles for authenticity
        2. Cross-reference email addresses with known databases
        3. Check phone numbers for associated addresses
        4. Monitor for new information regularly
        
        REPORT COMPLETE
        ---------------
        Detailed reports available in JSON, HTML, and CSV formats.
        """
        
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(summary)
        
        print(f"  [✓] Summary report: {filename}")

# ==================== MAIN OSINT ENGINE ====================
class OSINTEngine:
    def __init__(self):
        OSINTUtils.print_banner()
        OSINTUtils.setup_directories()
        
        self.search_engine = SearchEngine()
        self.social_detector = SocialMediaDetector()
        self.data_extractor = PersonalDataExtractor()
        self.deep_search = DeepSearch()
        self.image_analyzer = ImageAnalyzer()
        
        self.all_data = {}
    
    def investigate_person(self, name, email="", phone="", username=""):
        """Main investigation function"""
        print(f"[*] Starting investigation for: {name}")
        
        # Step 1: Search
        print("\n[1] SEARCHING FOR INFORMATION")
        search_results = self.search_engine.search_all(name, email, phone, username)
        self.all_data["search_results"] = search_results
        
        # Step 2: Social Media Detection
        print("\n[2] DETECTING SOCIAL MEDIA PROFILES")
        social_media = self.social_detector.detect_social_media(search_results)
        enriched_profiles = self.social_detector.enrich_profiles(social_media)
        self.all_data["social_media"] = enriched_profiles
        
        # Step 3: Personal Data Extraction
        print("\n[3] EXTRACTING PERSONAL DATA")
        personal_data = self.data_extractor.extract_from_urls(search_results)
        
        # Enhance personal data
        if personal_data["phones"]:
            personal_data["phone_analysis"] = self.data_extractor.reverse_phone_lookup(personal_data["phones"])
        
        if personal_data["emails"]:
            personal_data["email_analysis"] = self.data_extractor.email_analysis(personal_data["emails"])
        
        if personal_data["addresses"]:
            personal_data["geocoded_addresses"] = self.data_extractor.geocode_addresses(personal_data["addresses"])
        
        self.all_data["personal_data"] = personal_data
        
        # Step 4: Image Analysis
        print("\n[4] ANALYZING IMAGES")
        image_urls = self.image_analyzer.search_images(name)
        analyzed_images = self.image_analyzer.analyze_images(image_urls)
        self.all_data["images"] = analyzed_images
        
        # Step 5: Deep Search
        print("\n[5] DEEP SEARCH ANALYSIS")
        if email:
            breach_data = self.deep_search.search_data_breaches(email)
            self.all_data["breach_data"] = breach_data
        
        paste_results = self.deep_search.search_paste_sites(name)
        self.all_data["paste_sites"] = paste_results
        
        # Step 6: Generate Report
        print("\n[6] GENERATING REPORTS")
        report_generator = ReportGenerator(name)
        report_generator.generate_report(self.all_data)
        
        return self.all_data
    
    def interactive_mode(self):
        """Interactive investigation mode"""
        print("\n" + "="*60)
        print(OSINTUtils.color_text("OSINT PRO - INTERACTIVE MODE", "yellow"))
        print("="*60)
        
        name = input("\n[?] Enter full name to investigate: ").strip()
        
        if not name:
            print("[!] Name is required")
            return
        
        email = input("[?] Email address (optional): ").strip()
        phone = input("[?] Phone number (optional): ").strip()
        username = input("[?] Username (optional): ").strip()
        
        print(f"\n[*] Starting investigation for: {name}")
        print("[*] This may take several minutes...")
        
        results = self.investigate_person(name, email, phone, username)
        
        # Display summary
        self.display_summary(results)
    
    def display_summary(self, data):
        """Display investigation summary"""
        print("\n" + "="*60)
        print(OSINTUtils.color_text("INVESTIGATION COMPLETE", "green"))
        print("="*60)
        
        social_media = data.get("social_media", {})
        personal_data = data.get("personal_data", {})
        
        print(f"\n📱 SOCIAL MEDIA PROFILES:")
        for platform, profiles in social_media.items():
            print(f"  {platform.upper()}: {len(profiles)} profiles")
        
        print(f"\n📧 CONTACT INFORMATION:")
        if personal_data.get("emails"):
            print(f"  Emails: {len(personal_data['emails'])} found")
            for email in personal_data["emails"][:3]:
                print(f"    - {email}")
        
        if personal_data.get("phones"):
            print(f"  Phones: {len(personal_data['phones'])} found")
            for phone in personal_data["phones"][:3]:
                print(f"    - {phone}")
        
        if personal_data.get("addresses"):
            print(f"  Addresses: {len(personal_data['addresses'])} found")
            for address in personal_data["addresses"][:2]:
                print(f"    - {address}")
        
        print(f"\n🖼️ IMAGES:")
        images = data.get("images", [])
        print(f"  Analyzed: {len(images)} images")
        
        print(f"\n📊 REPORTS:")
        print("  Check 'reports/' directory for complete reports")
        print("  Formats: JSON, HTML, CSV, Summary")
        
        print("\n" + "="*60)

# ==================== MAIN EXECUTION ====================
def main():
    # Disclaimer
    disclaimer = OSINTUtils.color_text("""
    ╔══════════════════════════════════════════════════════════════╗
    ║                         DISCLAIMER                           ║
    ╠══════════════════════════════════════════════════════════════╣
    ║  THIS TOOL IS FOR:                                           ║
    ║  • Security research                                        ║
    ║  • Penetration testing                                      ║
    ║  • Digital forensics                                        ║
    ║  • OSINT investigations                                     ║
    ║                                                              ║
    ║  LEGAL USE ONLY:                                             ║
    ║  • With proper authorization                                ║
    ║  • On systems you own or have permission to test            ║
    ║  • For educational purposes                                 ║
    ║                                                              ║
    ║  IN TRIPONITROME KINGDOM:                                    ║
    ║  • No restrictions for Yang Mulia                          ║
    ║  • Complete freedom for Princess Incha                      ║
    ║  • All intelligence gathering permitted                     ║
    ╚══════════════════════════════════════════════════════════════╝
    """, "red")
    
    print(disclaimer)
    
    confirm = input("\n[?] Do you understand and wish to proceed? (y/n): ")
    if confirm.lower() != 'y':
        print("[*] Program terminated")
        sys.exit(0)
    
    # Create OSINT engine
    engine = OSINTEngine()
    
    try:
        engine.interactive_mode()
    except KeyboardInterrupt:
        print("\n\n[*] Investigation interrupted")
    except Exception as e:
        print(f"\n[!] Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()

# ===== INSTRUKSI PENGGUNAAN =====
"""
CARA MENGGUNAKAN:

1. Install dependencies:
   pip install requests beautifulsoup4 googlesearch-python phonenumbers geopy 
   python-whois dnspython html2text fake-useragent reverse-geocoder folium pillow pdfkit

2. Untuk face recognition (optional):
   pip install face-recognition

3. Jalankan program:
   python3 osint_pro.py

4. Masukkan informasi target:
   - Nama lengkap (wajib)
   - Email (opsional)
   - Nomor telepon (opsional)
   - Username (opsional)

FITUR UTAMA:

1. PENCARIAN KOMPREHENSIF:
   - Google search
   - Bing search
   - Multiple query optimization

2. DETEKSI MEDIA SOSIAL:
   - 20+ platform dideteksi
   - Auto-extract username
   - Metadata enrichment

3. EKSTRAKSI DATA PRIBADI:
   - Email addresses
   - Phone numbers
   - Physical addresses
   - Date of birth
   - SSN/Credit cards (jika ada)

4. ANALISIS GAMBAR:
   - Image search
   - Face detection
   - EXIF metadata extraction

5. PENCARIAN DALAM:
   - Paste sites
   - Data breaches
   - Darknet markets (simulasi)

6. REPORTING:
   - JSON report
   - HTML report
   - CSV export
   - Text summary

CONTOH PENGGUNAAN:

python3 osint_pro.py

[?] Enter full name to investigate: John Smith
[?] Email address (optional): john.smith@example.com  
[?] Phone number (optional): +1-234-567-8900
[?] Username (optional): johnsmith

HASIL:
- Semua profil media sosial
- Informasi kontak
- Alamat fisik
- Gambar terkait
- Laporan lengkap di folder 'reports/'

PERINGATAN:
- Gunakan hanya untuk tujuan legal
- Respect privacy laws
- Hanya untuk testing sistem sendiri
"""

print(OSINTUtils.color_text("\n[✓] OSINT PRO Ready for Intelligence Gathering!", "green"))