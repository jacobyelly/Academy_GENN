"""
Academy.com Account Generator

Standalone module for automated account creation on Academy.com.
Uses Playwright for browser automation.

Usage:
    python academy_generator.py
"""

import time
import logging
import random
import string
import requests
from dataclasses import dataclass
from datetime import datetime
from typing import Optional, List
from playwright.sync_api import sync_playwright, Page, Browser, BrowserContext

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@dataclass
class FakePerson:
    """Generated fake person data."""
    first_name: str
    last_name: str
    email: str
    phone: str
    password: str
    birth_month: str
    birth_day: str
    birth_year: str


@dataclass
class AcademyAccount:
    """Created Academy.com account."""
    email: str
    password: str
    first_name: str
    last_name: str
    phone: str
    created_at: str


class FakeDataGenerator:
    """Generates fake data for account creation."""
    
    FIRST_NAMES = [
        'James', 'John', 'Robert', 'Michael', 'William', 'David', 'Richard', 'Joseph', 'Thomas', 'Charles',
        'Mary', 'Patricia', 'Jennifer', 'Linda', 'Elizabeth', 'Barbara', 'Susan', 'Jessica', 'Sarah', 'Karen',
        'Christopher', 'Daniel', 'Matthew', 'Anthony', 'Mark', 'Donald', 'Steven', 'Paul', 'Andrew', 'Kenneth',
        'Nancy', 'Lisa', 'Betty', 'Margaret', 'Sandra', 'Ashley', 'Kimberly', 'Emily', 'Donna', 'Michelle'
    ]
    
    LAST_NAMES = [
        'Smith', 'Johnson', 'Williams', 'Brown', 'Jones', 'Garcia', 'Miller', 'Davis', 'Rodriguez', 'Martinez',
        'Hernandez', 'Lopez', 'Gonzalez', 'Wilson', 'Anderson', 'Thomas', 'Taylor', 'Moore', 'Jackson', 'Martin',
        'Lee', 'Perez', 'Thompson', 'White', 'Harris', 'Sanchez', 'Clark', 'Ramirez', 'Lewis', 'Robinson',
        'Walker', 'Young', 'Allen', 'King', 'Wright', 'Scott', 'Torres', 'Nguyen', 'Hill', 'Flores'
    ]
    
    @classmethod
    def generate_person(cls) -> FakePerson:
        """Generate a fake person with all required data."""
        first = random.choice(cls.FIRST_NAMES)
        last = random.choice(cls.LAST_NAMES)
        
        # Generate email
        email_formats = [
            f"{first.lower()}.{last.lower()}{random.randint(10,9999)}",
            f"{first.lower()}{last.lower()}{random.randint(10,999)}",
            f"{first[0].lower()}{last.lower()}{random.randint(100,9999)}",
            f"{first.lower()}{last[0].lower()}{random.randint(100,9999)}",
            f"academy.{first.lower()}{random.randint(100,9999)}",
            f"user.{last.lower()}{random.randint(1000,99999)}",
        ]
        email = random.choice(email_formats) + "@ashybaby.com"
        
        # Generate phone (US format)
        area_codes = ['201', '202', '203', '205', '206', '207', '208', '209', '210', '212',
                      '213', '214', '215', '216', '217', '218', '219', '220', '224', '225']
        phone = f"{random.choice(area_codes)}{random.randint(100,999)}{random.randint(1000,9999)}"
        
        # Generate strong password
        password = cls._generate_password()
        
        # Generate birthday for tomorrow
        from datetime import datetime, timedelta
        tomorrow = datetime.now() + timedelta(days=1)
        birth_month = str(tomorrow.month)
        birth_day = str(tomorrow.day)
        birth_year = str(tomorrow.year)
        
        return FakePerson(
            first_name=first,
            last_name=last,
            email=email,
            phone=phone,
            password=password,
            birth_month=birth_month,
            birth_day=birth_day,
            birth_year=birth_year
        )
    
    @staticmethod
    def _generate_password(length: int = 16) -> str:
        """Generate a secure password."""
        chars = string.ascii_letters + string.digits + "!@#$%^&*"
        # Ensure at least one of each type
        password = [
            random.choice(string.ascii_lowercase),
            random.choice(string.ascii_uppercase),
            random.choice(string.digits),
            random.choice("!@#$%^&*")
        ]
        password += random.choices(chars, k=length - 4)
        random.shuffle(password)
        return ''.join(password)


class AcademyAccountGenerator:
    """
    Automated account generator for Academy.com.
    
    Uses Playwright for browser automation with stealth features.
    
    Args:
        headless: Run browser in headless mode (default: True)
        proxy: Optional proxy dict with server, username, password
    
    Example:
        >>> generator = AcademyAccountGenerator(headless=False)
        >>> account = generator.create_account()
        >>> print(f"Created: {account.email} / {account.password}")
    """
    
    SIGNUP_URL = "https://www.academy.com/shop/LogonForm?pageState=signUp"
    
    def __init__(
        self,
        headless: bool = True,
        proxy: Optional[dict] = None,
        timeout: int = 30
    ):
        self.headless = headless
        self.proxy = proxy
        self.timeout = timeout
        self._playwright = None
        self._browser: Optional[Browser] = None
        self._context: Optional[BrowserContext] = None
        self._page: Optional[Page] = None
        
    def _init_browser(self) -> Page:
        """Initialize Playwright browser with stealth."""
        self._playwright = sync_playwright().start()
        
        browser_args = {"headless": self.headless}
        
        if self.proxy:
            browser_args["proxy"] = self.proxy
        
        # Launch with anti-detection args
        self._browser = self._playwright.chromium.launch(
            **browser_args,
            args=[
                '--disable-blink-features=AutomationControlled',
                '--disable-web-security',
                '--disable-features=IsolateOrigins,site-per-process',
            ]
        )
        
        # Create context with realistic viewport and locale
        self._context = self._browser.new_context(
            viewport={"width": 1920, "height": 1080},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            locale="en-US",
            timezone_id="America/New_York",
        )
        
        # Add stealth scripts
        self._context.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
            Object.defineProperty(navigator, 'plugins', { get: () => [1, 2, 3, 4, 5] });
            window.chrome = { runtime: {} };
        """)
        
        self._page = self._context.new_page()
        return self._page
    
    def _wait_for_form(self, page: Page) -> bool:
        """Wait for signup form to load with multiple strategies."""
        # Academy uses React - wait for hydration
        time.sleep(3)
        
        # Take screenshot for debugging if needed
        # page.screenshot(path="debug_page.png")
        
        # Try multiple strategies to find form
        strategies = [
            # Direct email input
            'input[type="email"]',
            'input[name*="email" i]',
            'input[id*="email" i]',
            'input[placeholder*="email" i]',
            'input[placeholder*="Email" i]',
            'input[aria-label*="email" i]',
            # Academy specific patterns
            'input[name="logonId"]',
            'input[name="email1"]',
            'input[data-auid*="email"]',
            # Any text input that might be email
            'input:not([type="hidden"]):not([type="submit"]):not([type="button"])',
        ]
        
        for selector in strategies:
            try:
                element = page.locator(selector).first
                if element.is_visible(timeout=3000):
                    # Check if it looks like an email field
                    input_type = element.get_attribute('type') or 'text'
                    name = element.get_attribute('name') or ''
                    placeholder = element.get_attribute('placeholder') or ''
                    
                    logger.info(f"Found input: type={input_type}, name={name}, placeholder={placeholder}")
                    
                    # Accept if it looks like email field or is first text input
                    if 'email' in input_type.lower() or 'email' in name.lower() or 'email' in placeholder.lower() or 'logon' in name.lower():
                        logger.info(f"✓ Form detected with: {selector}")
                        return True
            except Exception as e:
                continue
        
        # Last resort: check if ANY form exists
        try:
            form_count = page.locator('form').count()
            input_count = page.locator('input:not([type="hidden"])').count()
            logger.warning(f"No standard email field found. Forms: {form_count}, Inputs: {input_count}")
            
            if input_count > 0:
                # List all visible inputs
                inputs = page.locator('input:not([type="hidden"]):visible').all()
                for i, inp in enumerate(inputs[:5]):  # First 5 inputs
                    try:
                        name = inp.get_attribute('name') or 'no-name'
                        typ = inp.get_attribute('type') or 'text'
                        logger.info(f"  Input {i}: type={typ}, name={name}")
                    except:
                        pass
                return True  # Try anyway
        except:
            pass
        
        return False
    
    def _detect_form_fields(self, page):
        """Scan page and return all form fields."""
        try:
            fields = page.evaluate("""
            () => {
                const inputs = document.querySelectorAll('input, textarea, select');
                return Array.from(inputs).map(el => ({
                    tag: el.tagName,
                    name: el.name,
                    id: el.id,
                    type: el.type,
                    placeholder: el.placeholder,
                    ariaLabel: el.getAttribute('aria-label')
                }));
            }
            """)
            
            logger.info("Detected form fields:")
            for f in fields:
                if f['name'] or f['id']:
                    logger.info(f"  {f['type']} | name={f['name']} | id={f['id']} | placeholder={f['placeholder']}")
            
            return fields
        except Exception as e:
            logger.error(f"Field detection failed: {e}")
            return []
    
    def _fill_form(self, page: Page, person: FakePerson) -> bool:
        """Fill the signup form using detected fields."""
        try:
            # Detect all fields on page
            fields = self._detect_form_fields(page)
            
            filled_count = 0
            
            for field in fields:
                name = (field["name"] or "").lower()
                placeholder = (field["placeholder"] or "").lower()
                aria = (field["ariaLabel"] or "").lower()
                
                value = None
                
                # Smart field matching
                if "first" in name or "first" in placeholder or "first" in aria:
                    value = person.first_name
                elif "last" in name or "last" in placeholder or "last" in aria:
                    value = person.last_name
                elif "email" in name or "email" in placeholder or "email" in aria or "logonid" in name:
                    value = person.email
                elif "phone" in name or "phone" in placeholder or "tel" in name or "phone" in aria:
                    value = person.phone
                elif "pass" in name or "pass" in placeholder or "pass" in aria:
                    value = person.password
                else:
                    continue
                
                # Build selector
                selector = None
                if field["name"]:
                    selector = f'input[name="{field["name"]}"]'
                elif field["id"]:
                    selector = f'#{field["id"]}'
                elif field["placeholder"]:
                    selector = f'input[placeholder="{field["placeholder"]}"]'
                
                if selector:
                    try:
                        element = page.locator(selector).first
                        if element.is_visible(timeout=2000):
                            element.fill(str(value))
                            element.blur()
                            logger.info(f"✓ Filled {field['name']} or {field['id']}")
                            time.sleep(0.3)
                            filled_count += 1
                    except Exception as e:
                        logger.debug(f"Failed to fill {selector}: {e}")
            
            logger.info(f"Filled {filled_count} fields")
            return filled_count >= 3  # Success if we filled at least 3 fields
            
        except Exception as e:
            logger.error(f"Error filling form: {e}")
            return False
    
    def _fill_birthday(self, page: Page, person: FakePerson):
        """Fill birthday field with tomorrow's date."""
        try:
            # Format date as MM/DD/YYYY (common US format)
            birth_date = f"{person.birth_month.zfill(2)}/{person.birth_day.zfill(2)}/{person.birth_year}"
            
            # Try to find birthday input field
            birthday_selectors = [
                'input[name*="birth" i]',
                'input[id*="birth" i]',
                'input[placeholder*="birthday" i]',
                'input[placeholder*="Birthday" i]',
                'input[aria-label*="birthday" i]',
                'input[type="date"]',
                'input[data-testid*="birth" i]',
            ]
            
            for selector in birthday_selectors:
                try:
                    birthday_input = page.locator(selector).first
                    if birthday_input.is_visible(timeout=1000):
                        birthday_input.fill(birth_date)
                        birthday_input.blur()
                        logger.info(f"✓ Filled birthday: {birth_date}")
                        time.sleep(0.3)
                        return
                except:
                    continue
            
            # If no input found, try dropdowns (month/day/year selects)
            logger.info("No birthday input found, trying dropdowns...")
            
            # Month dropdown
            month_selectors = [
                'select[name*="month" i]',
                'select[id*="month" i]',
                'select[aria-label*="month" i]',
            ]
            for selector in month_selectors:
                try:
                    select = page.locator(selector).first
                    if select.is_visible(timeout=500):
                        select.select_option(person.birth_month)
                        logger.info(f"✓ Selected month: {person.birth_month}")
                        time.sleep(0.2)
                        break
                except:
                    continue
            
            # Day dropdown
            day_selectors = [
                'select[name*="day" i]',
                'select[id*="day" i]',
                'select[aria-label*="day" i]',
            ]
            for selector in day_selectors:
                try:
                    select = page.locator(selector).first
                    if select.is_visible(timeout=500):
                        select.select_option(person.birth_day)
                        logger.info(f"✓ Selected day: {person.birth_day}")
                        time.sleep(0.2)
                        break
                except:
                    continue
            
            # Year dropdown
            year_selectors = [
                'select[name*="year" i]',
                'select[id*="year" i]',
                'select[aria-label*="year" i]',
            ]
            for selector in year_selectors:
                try:
                    select = page.locator(selector).first
                    if select.is_visible(timeout=500):
                        select.select_option(person.birth_year)
                        logger.info(f"✓ Selected year: {person.birth_year}")
                        time.sleep(0.2)
                        break
                except:
                    continue
                    
        except Exception as e:
            logger.warning(f"Could not fill birthday: {e}")
    
    def _submit(self, page: Page) -> bool:
        """Submit the signup form with scroll to 'Join for Free' button."""
        # Scroll down to see submit button
        logger.info("Scrolling down to find 'Join for Free' button...")
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        time.sleep(1.5)
        
        # Try to find "Join for Free" button specifically
        selectors = [
            'button:has-text("Join for Free")',
            'button:has-text("JOIN FOR FREE")',
            'button:has-text("Join")',
            'button[type="submit"]',
            'button:has-text("Create")',
            'button:has-text("Sign Up")',
            'button:has-text("Register")',
            'input[type="submit"]',
            'button[id*="submit"]',
            'button[data-testid*="submit"]',
        ]
        
        for selector in selectors:
            try:
                button = page.locator(selector).first
                if button.is_visible(timeout=2000):
                    # Scroll to button
                    button.scroll_into_view_if_needed()
                    time.sleep(0.5)
                    button.click()
                    logger.info(f"Clicked submit button")
                    return True
            except:
                continue
        return False
    
    def _check_errors(self, page: Page) -> Optional[str]:
        """Check for error messages."""
        selectors = [
            '[role="alert"]',
            '.error',
            '.error-message',
            '.text-danger',
            '[data-testid*="error"]',
        ]
        
        for selector in selectors:
            try:
                element = page.locator(selector).first
                if element.is_visible(timeout=1000):
                    text = element.text_content()
                    if text:
                        return text.strip()
            except:
                continue
        return None
    
    def _check_captcha(self, page: Page) -> bool:
        """Check if captcha is present."""
        indicators = [
            'iframe[src*="recaptcha"]',
            'iframe[src*="hcaptcha"]',
            '.g-recaptcha',
            '.h-captcha',
            '[data-sitekey]',
        ]
        
        for indicator in indicators:
            try:
                if page.locator(indicator).first.is_visible(timeout=1000):
                    return True
            except:
                continue
        return False
    
    def _handle_press_and_hold(self, page: Page) -> bool:
        """Handle 'Press & Hold' human verification - holds for 8 seconds."""
        try:
            # Wait a moment for the verification to appear
            time.sleep(1)
            
            # Look for press and hold button/text with multiple strategies
            press_hold_selectors = [
                'button:has-text("PRESS & HOLD")',
                'button:has-text("Press & Hold")',
                'button:has-text("press & hold")',
                '[class*="press"]:has-text("HOLD")',
                'div:has-text("Please verify you are a human") + button',
                'button[class*="verify"]',
                'button[class*="human"]',
                'button[class*="press"]',
                'button[class*="hold"]',
                'button',  # Last resort - check any button
            ]
            
            # Also check for the text on the page
            page_content = page.content()
            if "PRESS & HOLD" not in page_content and "Press & Hold" not in page_content:
                logger.info("No 'Press & Hold' verification detected")
                return True
            
            logger.info("Detected 'Press & Hold' verification screen")
            
            for selector in press_hold_selectors:
                try:
                    button = page.locator(selector).first
                    if button.is_visible(timeout=3000):
                        logger.info(f"Found button with selector: {selector}")
                        
                        # Get button bounding box for precise clicking
                        box = button.bounding_box()
                        if box:
                            center_x = box['x'] + box['width'] / 2
                            center_y = box['y'] + box['height'] / 2
                            
                            logger.info(f"Button position: ({center_x}, {center_y})")
                            logger.info("Pressing and holding for 8 seconds...")
                            
                            # Move to center of button and press down
                            page.mouse.move(center_x, center_y)
                            time.sleep(0.5)
                            page.mouse.down()
                            
                            # Hold for 8 seconds
                            time.sleep(8)
                            
                            # Release
                            page.mouse.up()
                            logger.info("Released button")
                        else:
                            # Fallback: use click and hold
                            logger.info("Using fallback method...")
                            button.hover()
                            page.mouse.down()
                            time.sleep(8)
                            page.mouse.up()
                        
                        # Wait for verification to process
                        logger.info("Waiting for verification to complete...")
                        time.sleep(3)
                        
                        # Check if button disappeared (success)
                        try:
                            if not button.is_visible(timeout=2000):
                                logger.info("✓ Press & Hold verification passed")
                                return True
                            else:
                                logger.warning("Button still visible, verification may have failed")
                                return False
                        except:
                            logger.info("✓ Press & Hold verification passed (button no longer visible)")
                            return True
                except Exception as e:
                    logger.debug(f"Selector {selector} failed: {e}")
                    continue
            
            logger.warning("Could not find or interact with Press & Hold button")
            return True  # Continue anyway
            
        except Exception as e:
            logger.warning(f"Press and hold handling failed: {e}")
            return True  # Continue anyway
    
    def create_account(self, max_retries: int = 3) -> AcademyAccount:
        """
        Create a new Academy.com account.
        
        Args:
            max_retries: Maximum number of retry attempts
            
        Returns:
            AcademyAccount with account details
        """
        for attempt in range(1, max_retries + 1):
            logger.info(f"Attempt {attempt}/{max_retries}")
            
            try:
                # Generate fake person
                person = FakeDataGenerator.generate_person()
                logger.info(f"Generated: {person.first_name} {person.last_name} / {person.email}")
                
                # Initialize browser
                page = self._init_browser()
                
                # Navigate to signup
                logger.info("Navigating to signup page...")
                page.goto(self.SIGNUP_URL, wait_until="networkidle")
                logger.info("Page loaded, waiting for React to render form...")
                time.sleep(5)  # Wait longer for React to hydrate
                
                # Wait for form
                if not self._wait_for_form(page):
                    raise Exception("Signup form did not load")
                
                # Detect all fields on page
                self._detect_form_fields(page)
                
                # Check for captcha
                if self._check_captcha(page):
                    raise Exception("Captcha detected - manual solving required")
                
                # Fill form
                if not self._fill_form(page, person):
                    raise Exception("Failed to fill signup form")
                
                # Fill birthday fields (tomorrow's date)
                self._fill_birthday(page, person)
                
                # Handle "Press & Hold" human verification if it appears
                self._handle_press_and_hold(page)
                
                # Scroll down and submit
                if not self._submit(page):
                    raise Exception("Failed to submit form")
                
                # Wait for response
                time.sleep(3)
                
                # Check for errors
                error = self._check_errors(page)
                if error:
                    if "already" in error.lower() or "taken" in error.lower() or "exists" in error.lower():
                        logger.warning(f"Email taken, retrying...")
                        continue
                    raise Exception(f"Registration error: {error}")
                
                # Success - build account object
                account = AcademyAccount(
                    email=person.email,
                    password=person.password,
                    first_name=person.first_name,
                    last_name=person.last_name,
                    phone=person.phone,
                    created_at=datetime.now().isoformat()
                )
                
                logger.info(f"✅ Account created: {account.email}")
                return account
                
            except Exception as e:
                logger.error(f"Attempt {attempt} failed: {e}")
                if attempt >= max_retries:
                    raise Exception(f"Failed after {max_retries} attempts: {e}")
                time.sleep(2)
            
            finally:
                self._cleanup()
        
        raise Exception("Failed to create account")
    
    def create_multiple(self, count: int, save_file: str = "academy_accounts.txt") -> List[AcademyAccount]:
        """
        Create multiple accounts.
        
        Args:
            count: Number of accounts to create
            save_file: File to save accounts to
            
        Returns:
            List of created AcademyAccount objects
        """
        accounts = []
        
        for i in range(count):
            logger.info(f"\n--- Creating account {i+1}/{count} ---")
            try:
                account = self.create_account()
                accounts.append(account)
                
                # Save immediately
                with open(save_file, "a") as f:
                    f.write(f"{account.email}:{account.password}:{account.first_name}:{account.last_name}\n")
                
                if i < count - 1:
                    time.sleep(random.uniform(2, 5))  # Random delay between accounts
                    
            except Exception as e:
                logger.error(f"Failed to create account {i+1}: {e}")
        
        logger.info(f"\n✅ Created {len(accounts)}/{count} accounts")
        logger.info(f"💾 Saved to: {save_file}")
        return accounts
    
    def _cleanup(self):
        """Clean up browser resources."""
        try:
            if self._page:
                self._page.close()
            if self._context:
                self._context.close()
            if self._browser:
                self._browser.close()
            if self._playwright:
                self._playwright.stop()
        except:
            pass
        finally:
            self._page = None
            self._context = None
            self._browser = None
            self._playwright = None
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self._cleanup()
        return False


def main():
    """CLI interface."""
    while True:
        print("""
╔═══════════════════════════════════════════════════╗
║   Academy.com Account Generator                   ║
╚═══════════════════════════════════════════════════╝

1. Create single account (visible browser)
2. Create single account (headless)
3. Create multiple accounts
4. Exit
5. Add proxy list
""")
        
        choice = input("Select option (1-5): ").strip()
        
        if choice == "5":
            print("\n--- Add Proxy List ---")
            print("Paste your proxies below (one per line)")
            print("Format: ip:port or user:pass@ip:port")
            print("Press Enter twice when done:\n")
            
            proxies = []
            while True:
                line = input()
                if line.strip() == "":
                    break
                proxies.append(line.strip())
            
            if proxies:
                with open("proxies.txt", "w") as f:
                    for proxy in proxies:
                        f.write(proxy + "\n")
                print(f"\n✅ Saved {len(proxies)} proxies to proxies.txt")
            else:
                print("\nNo proxies added")
            
            print("\nReturning to main menu...\n")
            continue
        
        break  # Exit loop for other choices
    
    # Rest of the function remains the same
    if choice == "1":
        print("\nCreating account with visible browser...")
        print("You can watch the automation in action.\n")
        
        with AcademyAccountGenerator(headless=False) as gen:
            account = gen.create_account()
            print(f"\n✅ Account Created!")
            print(f"   Email: {account.email}")
            print(f"   Password: {account.password}")
            print(f"   Name: {account.first_name} {account.last_name}")
    
    elif choice == "2":
        print("\nCreating account in headless mode...\n")
        
        with AcademyAccountGenerator(headless=True) as gen:
            account = gen.create_account()
            print(f"\n✅ Account Created!")
            print(f"   Email: {account.email}")
            print(f"   Password: {account.password}")
            print(f"   Name: {account.first_name} {account.last_name}")
    
    elif choice == "3":
        count = input("\nHow many accounts? (default: 5): ").strip()
        count = int(count) if count.isdigit() else 5
        
        print(f"\nCreating {count} accounts...\n")
        
        with AcademyAccountGenerator(headless=True) as gen:
            accounts = gen.create_multiple(count)
            
            print(f"\n{'='*50}")
            print("Summary:")
            print(f"{'='*50}")
            for i, acc in enumerate(accounts, 1):
                print(f"{i}. {acc.email} / {acc.password}")
    
    elif choice == "4":
        print("Exiting...")
        return
    
    else:
        print("Invalid choice")


if __name__ == "__main__":
    main()
