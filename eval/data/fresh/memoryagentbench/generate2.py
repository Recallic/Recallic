#!/usr/bin/env python3
"""Generator for set2.json: a fresh "facts that change" (FactConsolidation-style) set.

Hand-written entity lists + relation templates, fixed seed, standard library only.
A long numbered list of short encyclopedic facts; some subject+relation pairs are
later re-stated with a different (counterfactual) value.  Rule: the fact with the
larger serial number wins.  Questions ask for the current (newest) value.

Run:  python3 generate2.py      (writes set2.json next to this file and validates it)
"""
import json
import os
import random
from collections import defaultdict

SEED = 20261204
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "set2.json")

TARGET_FACTS = 6000
N_UPDATED = 160
N_DOUBLE = 30
N_SINGLE = 100
N_MULTI = 50

# ---------------------------------------------------------------------------
# Hand-written entity data
# ---------------------------------------------------------------------------

# (country, capital, continent, currency, official language)
COUNTRIES = [
    ("France", "Paris", "Europe", "euro", "French"),
    ("Germany", "Berlin", "Europe", "euro", "German"),
    ("Italy", "Rome", "Europe", "euro", "Italian"),
    ("Spain", "Madrid", "Europe", "euro", "Spanish"),
    ("Portugal", "Lisbon", "Europe", "euro", "Portuguese"),
    ("Netherlands", "Amsterdam", "Europe", "euro", "Dutch"),
    ("Belgium", "Brussels", "Europe", "euro", "Dutch"),
    ("Austria", "Vienna", "Europe", "euro", "German"),
    ("Switzerland", "Bern", "Europe", "Swiss franc", "German"),
    ("Poland", "Warsaw", "Europe", "Polish zloty", "Polish"),
    ("Czech Republic", "Prague", "Europe", "Czech koruna", "Czech"),
    ("Hungary", "Budapest", "Europe", "Hungarian forint", "Hungarian"),
    ("Romania", "Bucharest", "Europe", "Romanian leu", "Romanian"),
    ("Greece", "Athens", "Europe", "euro", "Greek"),
    ("Croatia", "Zagreb", "Europe", "euro", "Croatian"),
    ("Serbia", "Belgrade", "Europe", "Serbian dinar", "Serbian"),
    ("Latvia", "Riga", "Europe", "euro", "Latvian"),
    ("Sweden", "Stockholm", "Europe", "Swedish krona", "Swedish"),
    ("Norway", "Oslo", "Europe", "Norwegian krone", "Norwegian"),
    ("Denmark", "Copenhagen", "Europe", "Danish krone", "Danish"),
    ("Finland", "Helsinki", "Europe", "euro", "Finnish"),
    ("Ireland", "Dublin", "Europe", "euro", "Irish"),
    ("United Kingdom", "London", "Europe", "pound sterling", "English"),
    ("Iceland", "Reykjavik", "Europe", "Icelandic krona", "Icelandic"),
    ("Russia", "Moscow", "Europe", "Russian ruble", "Russian"),
    ("Ukraine", "Kyiv", "Europe", "Ukrainian hryvnia", "Ukrainian"),
    ("Turkey", "Ankara", "Asia", "Turkish lira", "Turkish"),
    ("Egypt", "Cairo", "Africa", "Egyptian pound", "Arabic"),
    ("Nigeria", "Abuja", "Africa", "Nigerian naira", "English"),
    ("Kenya", "Nairobi", "Africa", "Kenyan shilling", "Swahili"),
    ("South Africa", "Pretoria", "Africa", "South African rand", "English"),
    ("Ethiopia", "Addis Ababa", "Africa", "Ethiopian birr", "Amharic"),
    ("Morocco", "Rabat", "Africa", "Moroccan dirham", "Arabic"),
    ("Ghana", "Accra", "Africa", "Ghanaian cedi", "English"),
    ("Tanzania", "Dodoma", "Africa", "Tanzanian shilling", "Swahili"),
    ("Senegal", "Dakar", "Africa", "West African CFA franc", "French"),
    ("Algeria", "Algiers", "Africa", "Algerian dinar", "Arabic"),
    ("India", "New Delhi", "Asia", "Indian rupee", "Hindi"),
    ("Pakistan", "Islamabad", "Asia", "Pakistani rupee", "Urdu"),
    ("Bangladesh", "Dhaka", "Asia", "Bangladeshi taka", "Bengali"),
    ("China", "Beijing", "Asia", "renminbi", "Mandarin Chinese"),
    ("Taiwan", "Taipei", "Asia", "New Taiwan dollar", "Mandarin Chinese"),
    ("Japan", "Tokyo", "Asia", "Japanese yen", "Japanese"),
    ("South Korea", "Seoul", "Asia", "South Korean won", "Korean"),
    ("Vietnam", "Hanoi", "Asia", "Vietnamese dong", "Vietnamese"),
    ("Thailand", "Bangkok", "Asia", "Thai baht", "Thai"),
    ("Indonesia", "Jakarta", "Asia", "Indonesian rupiah", "Indonesian"),
    ("Philippines", "Manila", "Asia", "Philippine peso", "Filipino"),
    ("Malaysia", "Kuala Lumpur", "Asia", "Malaysian ringgit", "Malay"),
    ("Iran", "Tehran", "Asia", "Iranian rial", "Persian"),
    ("Iraq", "Baghdad", "Asia", "Iraqi dinar", "Arabic"),
    ("Saudi Arabia", "Riyadh", "Asia", "Saudi riyal", "Arabic"),
    ("Israel", "Jerusalem", "Asia", "Israeli shekel", "Hebrew"),
    ("Nepal", "Kathmandu", "Asia", "Nepalese rupee", "Nepali"),
    ("Mongolia", "Ulaanbaatar", "Asia", "Mongolian tugrik", "Mongolian"),
    ("Kazakhstan", "Astana", "Asia", "Kazakhstani tenge", "Kazakh"),
    ("United States", "Washington, D.C.", "North America", "United States dollar", "English"),
    ("Canada", "Ottawa", "North America", "Canadian dollar", "English"),
    ("Mexico", "Mexico City", "North America", "Mexican peso", "Spanish"),
    ("Cuba", "Havana", "North America", "Cuban peso", "Spanish"),
    ("Jamaica", "Kingston", "North America", "Jamaican dollar", "English"),
    ("Brazil", "Brasilia", "South America", "Brazilian real", "Portuguese"),
    ("Argentina", "Buenos Aires", "South America", "Argentine peso", "Spanish"),
    ("Chile", "Santiago", "South America", "Chilean peso", "Spanish"),
    ("Peru", "Lima", "South America", "Peruvian sol", "Spanish"),
    ("Colombia", "Bogota", "South America", "Colombian peso", "Spanish"),
    ("Venezuela", "Caracas", "South America", "Venezuelan bolivar", "Spanish"),
    ("Uruguay", "Montevideo", "South America", "Uruguayan peso", "Spanish"),
    ("Australia", "Canberra", "Oceania", "Australian dollar", "English"),
    ("New Zealand", "Wellington", "Oceania", "New Zealand dollar", "English"),
    ("Fiji", "Suva", "Oceania", "Fijian dollar", "Fijian"),
]

# non-capital cities, grouped by country
CITY_GROUPS = {
    "Germany": ["Ulm", "Weil der Stadt", "Kiel", "Wurzburg", "Braunschweig", "Karlsruhe", "Mainz",
                "Frankfurt", "Lubeck", "Bonn", "Augsburg", "Eisenach", "Leipzig", "Munich", "Hamburg",
                "Cologne", "Schonhausen", "Herzogenaurach", "Trier", "Rocken", "Eisleben", "Stuttgart",
                "Wolfsburg", "Walldorf", "Gerlingen", "Dusseldorf", "Hanover", "Dortmund", "Heidelberg"],
    "United Kingdom": ["Grantham", "Shrewsbury", "Nottingham", "Edinburgh", "Darvel", "Greenock", "Oxford",
                       "Stratford-upon-Avon", "Steventon", "Portsmouth", "Yate", "Liverpool", "Dartford",
                       "Wellingborough", "Exeter", "Woodstock", "South Shields", "Tynemouth", "Manchester",
                       "Sheffield", "Salford", "Crawley", "Basildon", "Abingdon", "Glasgow", "Cambridge",
                       "Newbury", "Barry", "Birmingham", "Newcastle upon Tyne", "Aberdeen"],
    "United States": ["Milan, Ohio", "New York City", "Florida, Missouri", "Oak Park", "Lorain", "Saint Paul",
                      "Monroeville", "Cincinnati", "Detroit", "Knoxville", "Sacramento", "San Carlos",
                      "Aberdeen, Washington", "Warren, Ohio", "Tupelo", "Hodgenville", "Popes Creek", "Braintree",
                      "San Francisco", "San Jose", "Seattle", "East Lansing", "Albuquerque", "White Plains",
                      "Dearborn", "Chicago", "Boston", "Mobile", "St. Louis", "Niskayuna", "Deer Lodge",
                      "East Chicago", "Akron", "Saginaw", "Lynwood", "Louisville", "Nashville", "Sharon, Vermont",
                      "Summit", "Concord", "Honolulu", "Los Angeles", "Omaha", "Hartford", "Cupertino", "Redmond",
                      "Mountain View", "Menlo Park", "Austin", "Hawthorne", "Los Gatos", "Santa Clara", "Burbank",
                      "Atlanta", "Purchase", "Arlington", "Beaverton", "Bentonville", "Armonk", "Las Vegas",
                      "Athens, Georgia", "Green Bay", "Foxborough", "Cambridge, Massachusetts", "Stanford",
                      "New Haven", "Princeton", "Berkeley", "Pasadena", "Birmingham, Alabama", "Portland, Oregon",
                      "Portland, Maine", "Alexandria, Virginia"],
    "France": ["Dole", "Besancon", "Rouen", "Marseille", "Strasbourg", "Saumur", "Anchay", "Lille", "Noyon",
               "La Haye en Touraine", "Chateauroux", "Toulouse", "Clermont-Ferrand", "Clichy",
               "Boulogne-Billancourt", "Palaiseau", "Lyon"],
    "Italy": ["Pisa", "Bologna", "Como", "Florence", "Alessandria", "Rimini", "Venice", "Busseto", "Modena",
              "Renazzo", "Villar Perosa", "Reggiolo", "Vinci", "Caprese", "Fontana Liri", "Maranello",
              "Sant'Agata Bolognese", "Turin", "Milan", "Naples", "Padua"],
    "Russia": ["Tobolsk", "Yasnaya Polyana", "Taganrog", "Votkinsk", "Zavrazhye", "Kaliningrad", "Saint Petersburg"],
    "Croatia": ["Smiljan"],
    "Bangladesh": ["Mymensingh", "Tungipara"],
    "India": ["Erode", "Tiruchirappalli", "Kolkata", "Mumbai", "Motihari", "Shillong", "Varanasi", "Porbandar",
              "Prayagraj", "Navsari", "Chorwad", "Hyderabad", "Madurai", "Vaishali", "Bengaluru", "Chennai"],
    "Kenya": ["Nyeri", "Limuru", "Gatundu", "Kapsisiywa"],
    "South Africa": ["Bloemfontein", "Mvezo", "Johannesburg", "Cape Town"],
    "Algeria": ["Drean"],
    "Cuba": ["Santiago de las Vegas", "Biran"],
    "Japan": ["Kyoto", "Nagasaki", "Nagoya", "Hamamatsu", "Kosai", "Tosu", "Oshu", "Toyota City", "Osaka",
              "Nishinomiya"],
    "Nigeria": ["Ogidi", "Abeokuta", "Enugu", "Lagos"],
    "Turkey": ["Istanbul"],
    "Greece": ["Thessaloniki", "Heraklion", "Stagira"],
    "Colombia": ["Aracataca", "Barranquilla"],
    "Chile": ["Parral"],
    "Peru": ["Arequipa"],
    "Spain": ["Alcala de Henares", "Calzada de Calatrava", "Santpedor", "Manacor", "Malaga", "Figueres",
              "Azpeitia", "Alcobendas", "Leon", "Arteixo", "Barcelona", "Seville", "Salamanca", "Santander",
              "Santiago de Compostela"],
    "Brazil": ["Rio de Janeiro", "Itabuna", "Tres Coracoes", "Santo Amaro", "Caetes", "Sao Paulo",
               "Belo Horizonte", "Sao Jose dos Campos", "Santos"],
    "Argentina": ["Rosario", "Lanus", "San Miguel de Tucuman", "Lobos", "Los Toldos"],
    "China": ["Shaoxing", "Gaomi", "Shanghai", "Xi'an", "Hangzhou", "Shantou", "Shenzhen", "Qufu", "Shenyang",
              "Qingdao", "Cuiheng"],
    "South Korea": ["Daegu", "Uiryeong", "Chuncheon", "Gimhae", "Suwon", "Ulsan"],
    "Mexico": ["Guadalajara", "Coyoacan", "Guanajuato", "San Pablo Guelatao", "Monterrey"],
    "New Zealand": ["Pukerua Bay", "Hamilton", "Auckland"],
    "Canada": ["Kapuskasing", "Becancour", "Montreal", "Brantford", "Verdun", "Wingham", "Toronto", "Waterloo"],
    "Denmark": ["Odense", "Billund"],
    "Norway": ["Skien", "Adalsbruk", "Bergen"],
    "Sweden": ["Uppsala", "Vimmerby", "Jonkoping", "Almhult", "Jarfalla", "Gothenburg", "Lund", "Halmstad"],
    "Finland": ["Hameenlinna", "Espoo", "Kitee"],
    "Austria": ["Salzburg", "Baumgarten"],
    "Switzerland": ["Basel", "Zurich", "Vevey", "Geneva"],
    "Portugal": ["Funchal", "Setubal", "Porto", "Coimbra"],
    "Netherlands": ["Zundert", "Leiden", "Eindhoven"],
    "Belgium": ["Leuven"],
    "Poland": ["Zelazowa Wola", "Plonsk", "Popowo", "Krakow"],
    "Romania": ["Onesti"],
    "Jamaica": ["Nine Mile", "Sherwood Content"],
    "Tanzania": ["Zanzibar City", "Butiama"],
    "Ghana": ["Nkroful"],
    "Ethiopia": ["Ejersa Goro"],
    "Egypt": ["Alexandria", "Nagrig"],
    "Ireland": ["Ballina", "Limerick", "Swords"],
    "Pakistan": ["Karachi", "Nankana Sahib"],
    "Nepal": ["Lumbini"],
    "Taiwan": ["Tainan"],
    "Australia": ["Cootamundra", "Melbourne", "Sydney"],
    "Saudi Arabia": ["Dhahran"],
    "Israel": ["Tel Aviv"],
}

# (name, citizenship, birthplace, occupation, birth year)
PEOPLE = [
    # science and invention
    ("Albert Einstein", "Germany", "Ulm", "physicist", 1879),
    ("Marie Curie", "Poland", "Warsaw", "chemist", 1867),
    ("Isaac Newton", "United Kingdom", "Grantham", "mathematician", 1643),
    ("Charles Darwin", "United Kingdom", "Shrewsbury", "naturalist", 1809),
    ("Erasmus Darwin", "United Kingdom", "Nottingham", "physician", 1731),
    ("Nikola Tesla", "United States", "Smiljan", "inventor", 1856),
    ("Thomas Edison", "United States", "Milan, Ohio", "inventor", 1847),
    ("Alexander Graham Bell", "Canada", "Edinburgh", "inventor", 1847),
    ("Galileo Galilei", "Italy", "Pisa", "astronomer", 1564),
    ("Johannes Kepler", "Germany", "Weil der Stadt", "astronomer", 1571),
    ("Niels Bohr", "Denmark", "Copenhagen", "physicist", 1885),
    ("Max Planck", "Germany", "Kiel", "physicist", 1858),
    ("Werner Heisenberg", "Germany", "Wurzburg", "physicist", 1901),
    ("Erwin Schrodinger", "Austria", "Vienna", "physicist", 1887),
    ("Enrico Fermi", "Italy", "Rome", "physicist", 1901),
    ("Richard Feynman", "United States", "New York City", "physicist", 1918),
    ("Rosalind Franklin", "United Kingdom", "London", "chemist", 1920),
    ("Dmitri Mendeleev", "Russia", "Tobolsk", "chemist", 1834),
    ("Louis Pasteur", "France", "Dole", "microbiologist", 1822),
    ("Alexander Fleming", "United Kingdom", "Darvel", "microbiologist", 1881),
    ("Ada Lovelace", "United Kingdom", "London", "mathematician", 1815),
    ("Alan Turing", "United Kingdom", "London", "mathematician", 1912),
    ("Carl Friedrich Gauss", "Germany", "Braunschweig", "mathematician", 1777),
    ("Leonhard Euler", "Switzerland", "Basel", "mathematician", 1707),
    ("Srinivasa Ramanujan", "India", "Erode", "mathematician", 1887),
    ("C. V. Raman", "India", "Tiruchirappalli", "physicist", 1888),
    ("Hideki Yukawa", "Japan", "Tokyo", "physicist", 1907),
    ("Tim Berners-Lee", "United Kingdom", "London", "computer scientist", 1955),
    ("Grace Hopper", "United States", "New York City", "computer scientist", 1906),
    ("Linus Torvalds", "Finland", "Helsinki", "software engineer", 1969),
    ("Guglielmo Marconi", "Italy", "Bologna", "inventor", 1874),
    ("Alessandro Volta", "Italy", "Como", "physicist", 1745),
    ("James Watt", "United Kingdom", "Greenock", "inventor", 1736),
    ("Karl Benz", "Germany", "Karlsruhe", "engineer", 1844),
    ("Rudolf Diesel", "Germany", "Paris", "engineer", 1858),
    ("Johannes Gutenberg", "Germany", "Mainz", "inventor", 1400),
    ("Alfred Nobel", "Sweden", "Stockholm", "chemist", 1833),
    ("Anders Celsius", "Sweden", "Uppsala", "astronomer", 1701),
    ("Stephen Hawking", "United Kingdom", "Oxford", "physicist", 1942),
    ("Jagadish Chandra Bose", "India", "Mymensingh", "physicist", 1858),
    ("Jane Goodall", "United Kingdom", "London", "primatologist", 1934),
    ("Wangari Maathai", "Kenya", "Nyeri", "biologist", 1940),
    # writers
    ("William Shakespeare", "United Kingdom", "Stratford-upon-Avon", "playwright", 1564),
    ("Jane Austen", "United Kingdom", "Steventon", "novelist", 1775),
    ("Charles Dickens", "United Kingdom", "Portsmouth", "novelist", 1812),
    ("George Orwell", "United Kingdom", "Motihari", "novelist", 1903),
    ("Virginia Woolf", "United Kingdom", "London", "novelist", 1882),
    ("J. K. Rowling", "United Kingdom", "Yate", "novelist", 1965),
    ("J. R. R. Tolkien", "United Kingdom", "Bloemfontein", "novelist", 1892),
    ("Leo Tolstoy", "Russia", "Yasnaya Polyana", "novelist", 1828),
    ("Fyodor Dostoevsky", "Russia", "Moscow", "novelist", 1821),
    ("Anton Chekhov", "Russia", "Taganrog", "playwright", 1860),
    ("Victor Hugo", "France", "Besancon", "novelist", 1802),
    ("Albert Camus", "France", "Drean", "novelist", 1913),
    ("Gustave Flaubert", "France", "Rouen", "novelist", 1821),
    ("Marcel Proust", "France", "Paris", "novelist", 1871),
    ("Johann Wolfgang von Goethe", "Germany", "Frankfurt", "writer", 1749),
    ("Franz Kafka", "Czech Republic", "Prague", "novelist", 1883),
    ("Thomas Mann", "Germany", "Lubeck", "novelist", 1875),
    ("Heinrich Mann", "Germany", "Lubeck", "novelist", 1871),
    ("Miguel de Cervantes", "Spain", "Alcala de Henares", "novelist", 1547),
    ("Gabriel Garcia Marquez", "Colombia", "Aracataca", "novelist", 1927),
    ("Jorge Luis Borges", "Argentina", "Buenos Aires", "writer", 1899),
    ("Pablo Neruda", "Chile", "Parral", "poet", 1904),
    ("Isabel Allende", "Chile", "Lima", "novelist", 1942),
    ("Mario Vargas Llosa", "Peru", "Arequipa", "novelist", 1936),
    ("Octavio Paz", "Mexico", "Mexico City", "poet", 1914),
    ("Dante Alighieri", "Italy", "Florence", "poet", 1265),
    ("Umberto Eco", "Italy", "Alessandria", "novelist", 1932),
    ("Italo Calvino", "Italy", "Santiago de las Vegas", "novelist", 1923),
    ("Haruki Murakami", "Japan", "Kyoto", "novelist", 1949),
    ("Yukio Mishima", "Japan", "Tokyo", "novelist", 1925),
    ("Kazuo Ishiguro", "United Kingdom", "Nagasaki", "novelist", 1954),
    ("Rabindranath Tagore", "India", "Kolkata", "poet", 1861),
    ("Salman Rushdie", "United Kingdom", "Mumbai", "novelist", 1947),
    ("Arundhati Roy", "India", "Shillong", "novelist", 1961),
    ("Chinua Achebe", "Nigeria", "Ogidi", "novelist", 1930),
    ("Wole Soyinka", "Nigeria", "Abeokuta", "playwright", 1934),
    ("Chimamanda Ngozi Adichie", "Nigeria", "Enugu", "novelist", 1977),
    ("Ngugi wa Thiong'o", "Kenya", "Limuru", "novelist", 1938),
    ("Naguib Mahfouz", "Egypt", "Cairo", "novelist", 1911),
    ("Orhan Pamuk", "Turkey", "Istanbul", "novelist", 1952),
    ("Mark Twain", "United States", "Florida, Missouri", "novelist", 1835),
    ("Ernest Hemingway", "United States", "Oak Park", "novelist", 1899),
    ("Toni Morrison", "United States", "Lorain", "novelist", 1931),
    ("F. Scott Fitzgerald", "United States", "Saint Paul", "novelist", 1896),
    ("Harper Lee", "United States", "Monroeville", "novelist", 1926),
    ("Margaret Atwood", "Canada", "Ottawa", "novelist", 1939),
    ("Alice Munro", "Canada", "Wingham", "writer", 1931),
    ("James Joyce", "Ireland", "Dublin", "novelist", 1882),
    ("Oscar Wilde", "Ireland", "Dublin", "playwright", 1854),
    ("Samuel Beckett", "Ireland", "Dublin", "playwright", 1906),
    ("Henrik Ibsen", "Norway", "Skien", "playwright", 1828),
    ("Astrid Lindgren", "Sweden", "Vimmerby", "writer", 1907),
    ("Hans Christian Andersen", "Denmark", "Odense", "writer", 1805),
    ("Paulo Coelho", "Brazil", "Rio de Janeiro", "novelist", 1947),
    ("Jorge Amado", "Brazil", "Itabuna", "novelist", 1912),
    ("Nikos Kazantzakis", "Greece", "Heraklion", "novelist", 1883),
    ("Mikhail Bulgakov", "Russia", "Kyiv", "novelist", 1891),
    ("Lu Xun", "China", "Shaoxing", "writer", 1881),
    ("Mo Yan", "China", "Gaomi", "novelist", 1955),
    ("Patrick White", "Australia", "London", "novelist", 1912),
    # film directors
    ("Steven Spielberg", "United States", "Cincinnati", "film director", 1946),
    ("Martin Scorsese", "United States", "New York City", "film director", 1942),
    ("Stanley Kubrick", "United States", "New York City", "film director", 1928),
    ("Alfred Hitchcock", "United Kingdom", "London", "film director", 1899),
    ("Christopher Nolan", "United Kingdom", "London", "film director", 1970),
    ("Akira Kurosawa", "Japan", "Tokyo", "film director", 1910),
    ("Hayao Miyazaki", "Japan", "Tokyo", "animator", 1941),
    ("Federico Fellini", "Italy", "Rimini", "film director", 1920),
    ("Ingmar Bergman", "Sweden", "Uppsala", "film director", 1918),
    ("Satyajit Ray", "India", "Kolkata", "film director", 1921),
    ("Pedro Almodovar", "Spain", "Calzada de Calatrava", "film director", 1949),
    ("Guillermo del Toro", "Mexico", "Guadalajara", "film director", 1964),
    ("Alfonso Cuaron", "Mexico", "Mexico City", "film director", 1961),
    ("Bong Joon-ho", "South Korea", "Daegu", "film director", 1969),
    ("Park Chan-wook", "South Korea", "Seoul", "film director", 1963),
    ("Wong Kar-wai", "China", "Shanghai", "film director", 1958),
    ("Zhang Yimou", "China", "Xi'an", "film director", 1950),
    ("Jean-Luc Godard", "France", "Paris", "film director", 1930),
    ("Francois Truffaut", "France", "Paris", "film director", 1932),
    ("Fritz Lang", "Austria", "Vienna", "film director", 1890),
    ("Werner Herzog", "Germany", "Munich", "film director", 1942),
    ("Peter Jackson", "New Zealand", "Pukerua Bay", "film director", 1961),
    ("James Cameron", "Canada", "Kapuskasing", "film director", 1954),
    ("Francis Ford Coppola", "United States", "Detroit", "film director", 1939),
    ("Sofia Coppola", "United States", "New York City", "film director", 1971),
    ("Quentin Tarantino", "United States", "Knoxville", "film director", 1963),
    ("Ridley Scott", "United Kingdom", "South Shields", "film director", 1937),
    ("Tony Scott", "United Kingdom", "Tynemouth", "film director", 1944),
    ("Andrei Tarkovsky", "Russia", "Zavrazhye", "film director", 1932),
    ("Sergei Eisenstein", "Russia", "Riga", "film director", 1898),
    ("Abbas Kiarostami", "Iran", "Tehran", "film director", 1940),
    ("Denis Villeneuve", "Canada", "Becancour", "film director", 1967),
    ("Greta Gerwig", "United States", "Sacramento", "film director", 1983),
    ("Kathryn Bigelow", "United States", "San Carlos", "film director", 1951),
    # musicians
    ("Freddie Mercury", "United Kingdom", "Zanzibar City", "singer", 1946),
    ("John Lennon", "United Kingdom", "Liverpool", "musician", 1940),
    ("Paul McCartney", "United Kingdom", "Liverpool", "musician", 1942),
    ("Mick Jagger", "United Kingdom", "Dartford", "singer", 1943),
    ("Bono", "Ireland", "Dublin", "singer", 1960),
    ("Bob Marley", "Jamaica", "Nine Mile", "musician", 1945),
    ("Bjork", "Iceland", "Reykjavik", "singer", 1965),
    ("Shakira", "Colombia", "Barranquilla", "singer", 1977),
    ("Fela Kuti", "Nigeria", "Abeokuta", "musician", 1938),
    ("Ravi Shankar", "India", "Varanasi", "musician", 1920),
    ("Ludwig van Beethoven", "Germany", "Bonn", "composer", 1770),
    ("Wolfgang Amadeus Mozart", "Austria", "Salzburg", "composer", 1756),
    ("Leopold Mozart", "Germany", "Augsburg", "composer", 1719),
    ("Johann Sebastian Bach", "Germany", "Eisenach", "composer", 1685),
    ("Johann Christian Bach", "Germany", "Leipzig", "composer", 1735),
    ("Frederic Chopin", "Poland", "Zelazowa Wola", "composer", 1810),
    ("Pyotr Ilyich Tchaikovsky", "Russia", "Votkinsk", "composer", 1840),
    ("Antonio Vivaldi", "Italy", "Venice", "composer", 1678),
    ("Giuseppe Verdi", "Italy", "Busseto", "composer", 1813),
    ("Edvard Grieg", "Norway", "Bergen", "composer", 1843),
    ("Jean Sibelius", "Finland", "Hameenlinna", "composer", 1865),
    ("Caetano Veloso", "Brazil", "Santo Amaro", "singer", 1942),
    ("Mercedes Sosa", "Argentina", "San Miguel de Tucuman", "singer", 1935),
    ("Kurt Cobain", "United States", "Aberdeen, Washington", "singer", 1967),
    ("Thom Yorke", "United Kingdom", "Wellingborough", "singer", 1968),
    ("Chris Martin", "United Kingdom", "Exeter", "singer", 1977),
    ("Dave Grohl", "United States", "Warren, Ohio", "musician", 1969),
    ("Agnetha Faltskog", "Sweden", "Jonkoping", "singer", 1950),
    ("Elvis Presley", "United States", "Tupelo", "singer", 1935),
    # politicians and leaders
    ("Abraham Lincoln", "United States", "Hodgenville", "politician", 1809),
    ("George Washington", "United States", "Popes Creek", "politician", 1732),
    ("John Adams", "United States", "Braintree", "politician", 1735),
    ("John Quincy Adams", "United States", "Braintree", "politician", 1767),
    ("Winston Churchill", "United Kingdom", "Woodstock", "politician", 1874),
    ("Mahatma Gandhi", "India", "Porbandar", "lawyer", 1869),
    ("Indira Gandhi", "India", "Prayagraj", "politician", 1917),
    ("Jawaharlal Nehru", "India", "Prayagraj", "politician", 1889),
    ("Nelson Mandela", "South Africa", "Mvezo", "politician", 1918),
    ("Charles de Gaulle", "France", "Lille", "politician", 1890),
    ("Otto von Bismarck", "Germany", "Schonhausen", "politician", 1815),
    ("Konrad Adenauer", "Germany", "Cologne", "politician", 1876),
    ("Simon Bolivar", "Venezuela", "Caracas", "military officer", 1783),
    ("Che Guevara", "Argentina", "Rosario", "revolutionary", 1928),
    ("Kwame Nkrumah", "Ghana", "Nkroful", "politician", 1909),
    ("Jomo Kenyatta", "Kenya", "Gatundu", "politician", 1897),
    ("Julius Nyerere", "Tanzania", "Butiama", "politician", 1922),
    ("Sun Yat-sen", "China", "Cuiheng", "physician", 1866),
    ("Mustafa Kemal Ataturk", "Turkey", "Thessaloniki", "military officer", 1881),
    ("Golda Meir", "Israel", "Kyiv", "politician", 1898),
    ("David Ben-Gurion", "Israel", "Plonsk", "politician", 1886),
    ("Benazir Bhutto", "Pakistan", "Karachi", "politician", 1953),
    ("Muhammad Ali Jinnah", "Pakistan", "Karachi", "lawyer", 1876),
    ("Sheikh Mujibur Rahman", "Bangladesh", "Tungipara", "politician", 1920),
    ("Pierre Trudeau", "Canada", "Montreal", "politician", 1919),
    ("Justin Trudeau", "Canada", "Ottawa", "politician", 1971),
    ("Angela Merkel", "Germany", "Hamburg", "politician", 1954),
    ("Margaret Thatcher", "United Kingdom", "Grantham", "politician", 1925),
    ("Jacinda Ardern", "New Zealand", "Hamilton", "politician", 1980),
    ("Julia Gillard", "Australia", "Barry", "politician", 1961),
    ("Luiz Inacio Lula da Silva", "Brazil", "Caetes", "politician", 1945),
    ("Juan Peron", "Argentina", "Lobos", "politician", 1895),
    ("Eva Peron", "Argentina", "Los Toldos", "politician", 1919),
    ("Benito Juarez", "Mexico", "San Pablo Guelatao", "politician", 1806),
    ("Fidel Castro", "Cuba", "Biran", "politician", 1926),
    ("Raul Castro", "Cuba", "Biran", "politician", 1931),
    ("Haile Selassie", "Ethiopia", "Ejersa Goro", "emperor", 1892),
    ("Gamal Abdel Nasser", "Egypt", "Alexandria", "politician", 1918),
    ("Vaclav Havel", "Czech Republic", "Prague", "playwright", 1936),
    ("Lech Walesa", "Poland", "Popowo", "politician", 1943),
    ("Olof Palme", "Sweden", "Stockholm", "politician", 1927),
    ("Gro Harlem Brundtland", "Norway", "Oslo", "politician", 1939),
    ("Mary Robinson", "Ireland", "Ballina", "politician", 1944),
    # business
    ("Steve Jobs", "United States", "San Francisco", "entrepreneur", 1955),
    ("Steve Wozniak", "United States", "San Jose", "engineer", 1950),
    ("Bill Gates", "United States", "Seattle", "entrepreneur", 1955),
    ("Paul Allen", "United States", "Seattle", "entrepreneur", 1953),
    ("Larry Page", "United States", "East Lansing", "computer scientist", 1973),
    ("Sergey Brin", "United States", "Moscow", "computer scientist", 1973),
    ("Jeff Bezos", "United States", "Albuquerque", "entrepreneur", 1964),
    ("Elon Musk", "United States", "Pretoria", "entrepreneur", 1971),
    ("Mark Zuckerberg", "United States", "White Plains", "entrepreneur", 1984),
    ("Jack Ma", "China", "Hangzhou", "entrepreneur", 1964),
    ("Ma Huateng", "China", "Shantou", "entrepreneur", 1971),
    ("Masayoshi Son", "Japan", "Tosu", "entrepreneur", 1957),
    ("Akio Morita", "Japan", "Nagoya", "entrepreneur", 1921),
    ("Soichiro Honda", "Japan", "Hamamatsu", "engineer", 1906),
    ("Kiichiro Toyoda", "Japan", "Kosai", "engineer", 1894),
    ("Ratan Tata", "India", "Mumbai", "industrialist", 1937),
    ("Jamsetji Tata", "India", "Navsari", "industrialist", 1839),
    ("Dhirubhai Ambani", "India", "Chorwad", "industrialist", 1932),
    ("Ingvar Kamprad", "Sweden", "Almhult", "entrepreneur", 1926),
    ("Amancio Ortega", "Spain", "Leon", "entrepreneur", 1936),
    ("Lee Byung-chul", "South Korea", "Uiryeong", "entrepreneur", 1910),
    ("Henry Ford", "United States", "Dearborn", "industrialist", 1863),
    ("Walt Disney", "United States", "Chicago", "entrepreneur", 1901),
    ("Enzo Ferrari", "Italy", "Modena", "entrepreneur", 1898),
    ("Ferruccio Lamborghini", "Italy", "Renazzo", "entrepreneur", 1916),
    ("Giovanni Agnelli", "Italy", "Villar Perosa", "industrialist", 1866),
    ("Adolf Dassler", "Germany", "Herzogenaurach", "entrepreneur", 1900),
    ("Rudolf Dassler", "Germany", "Herzogenaurach", "entrepreneur", 1898),
    ("Coco Chanel", "France", "Saumur", "fashion designer", 1883),
    ("Louis Vuitton", "France", "Anchay", "fashion designer", 1821),
    ("Reed Hastings", "United States", "Boston", "entrepreneur", 1960),
    ("Jensen Huang", "United States", "Tainan", "engineer", 1963),
    ("Satya Nadella", "United States", "Hyderabad", "engineer", 1967),
    ("Sundar Pichai", "United States", "Madurai", "engineer", 1972),
    ("Tim Cook", "United States", "Mobile", "engineer", 1960),
    ("Lisa Su", "United States", "Tainan", "engineer", 1969),
    ("Daniel Ek", "Sweden", "Stockholm", "entrepreneur", 1983),
    ("Niklas Zennstrom", "Sweden", "Jarfalla", "entrepreneur", 1966),
    ("Jack Dorsey", "United States", "St. Louis", "entrepreneur", 1976),
    ("Brian Chesky", "United States", "Niskayuna", "entrepreneur", 1981),
    # sport
    ("Pele", "Brazil", "Tres Coracoes", "footballer", 1940),
    ("Diego Maradona", "Argentina", "Lanus", "footballer", 1960),
    ("Lionel Messi", "Argentina", "Rosario", "footballer", 1987),
    ("Cristiano Ronaldo", "Portugal", "Funchal", "footballer", 1985),
    ("Ronaldo Nazario", "Brazil", "Rio de Janeiro", "footballer", 1976),
    ("Zinedine Zidane", "France", "Marseille", "football manager", 1972),
    ("Johan Cruyff", "Netherlands", "Amsterdam", "football manager", 1947),
    ("Pep Guardiola", "Spain", "Santpedor", "football manager", 1971),
    ("Alex Ferguson", "United Kingdom", "Glasgow", "football manager", 1941),
    ("Jurgen Klopp", "Germany", "Stuttgart", "football manager", 1967),
    ("Carlo Ancelotti", "Italy", "Reggiolo", "football manager", 1959),
    ("Jose Mourinho", "Portugal", "Setubal", "football manager", 1963),
    ("Arsene Wenger", "France", "Strasbourg", "football manager", 1949),
    ("Phil Jackson", "United States", "Deer Lodge", "basketball coach", 1945),
    ("Gregg Popovich", "United States", "East Chicago", "basketball coach", 1949),
    ("Michael Jordan", "United States", "New York City", "basketball player", 1963),
    ("LeBron James", "United States", "Akron", "basketball player", 1984),
    ("Serena Williams", "United States", "Saginaw", "tennis player", 1981),
    ("Venus Williams", "United States", "Lynwood", "tennis player", 1980),
    ("Roger Federer", "Switzerland", "Basel", "tennis player", 1981),
    ("Rafael Nadal", "Spain", "Manacor", "tennis player", 1986),
    ("Novak Djokovic", "Serbia", "Belgrade", "tennis player", 1987),
    ("Usain Bolt", "Jamaica", "Sherwood Content", "sprinter", 1986),
    ("Sachin Tendulkar", "India", "Mumbai", "cricketer", 1973),
    ("Don Bradman", "Australia", "Cootamundra", "cricketer", 1908),
    ("Muhammad Ali", "United States", "Louisville", "boxer", 1942),
    ("Wayne Gretzky", "Canada", "Brantford", "ice hockey player", 1961),
    ("Scotty Bowman", "Canada", "Verdun", "ice hockey coach", 1933),
    ("Bill Belichick", "United States", "Nashville", "American football coach", 1952),
    ("Eliud Kipchoge", "Kenya", "Kapsisiywa", "runner", 1984),
    ("Mohamed Salah", "Egypt", "Nagrig", "footballer", 1992),
    ("Nadia Comaneci", "Romania", "Onesti", "gymnast", 1961),
    ("Yao Ming", "China", "Shanghai", "basketball player", 1980),
    ("Shohei Ohtani", "Japan", "Oshu", "baseball player", 1994),
    ("Son Heung-min", "South Korea", "Chuncheon", "footballer", 1992),
    # art, philosophy, religion
    ("Leonardo da Vinci", "Italy", "Vinci", "painter", 1452),
    ("Michelangelo", "Italy", "Caprese", "sculptor", 1475),
    ("Pablo Picasso", "Spain", "Malaga", "painter", 1881),
    ("Vincent van Gogh", "Netherlands", "Zundert", "painter", 1853),
    ("Theo van Gogh", "Netherlands", "Zundert", "art dealer", 1857),
    ("Frida Kahlo", "Mexico", "Coyoacan", "painter", 1907),
    ("Diego Rivera", "Mexico", "Guanajuato", "painter", 1886),
    ("Claude Monet", "France", "Paris", "painter", 1840),
    ("Edouard Manet", "France", "Paris", "painter", 1832),
    ("Rembrandt", "Netherlands", "Leiden", "painter", 1606),
    ("Salvador Dali", "Spain", "Figueres", "painter", 1904),
    ("Katsushika Hokusai", "Japan", "Tokyo", "painter", 1760),
    ("Gustav Klimt", "Austria", "Baumgarten", "painter", 1862),
    ("Edvard Munch", "Norway", "Adalsbruk", "painter", 1863),
    ("Aristotle", "Greece", "Stagira", "philosopher", None),
    ("Plato", "Greece", "Athens", "philosopher", None),
    ("Socrates", "Greece", "Athens", "philosopher", None),
    ("Confucius", "China", "Qufu", "philosopher", None),
    ("Immanuel Kant", "Germany", "Kaliningrad", "philosopher", 1724),
    ("Friedrich Nietzsche", "Germany", "Rocken", "philosopher", 1844),
    ("Karl Marx", "Germany", "Trier", "philosopher", 1818),
    ("Jean-Paul Sartre", "France", "Paris", "philosopher", 1905),
    ("Simone de Beauvoir", "France", "Paris", "philosopher", 1908),
    ("Rene Descartes", "France", "La Haye en Touraine", "philosopher", 1596),
    ("Soren Kierkegaard", "Denmark", "Copenhagen", "philosopher", 1813),
    ("Baruch Spinoza", "Netherlands", "Amsterdam", "philosopher", 1632),
    ("Martin Luther", "Germany", "Eisleben", "theologian", 1483),
    ("John Calvin", "France", "Noyon", "theologian", 1509),
    ("Guru Nanak", "India", "Nankana Sahib", "religious leader", 1469),
    ("Siddhartha Gautama", "Nepal", "Lumbini", "religious leader", None),
    ("Mahavira", "India", "Vaishali", "religious leader", None),
    ("Joseph Smith", "United States", "Sharon, Vermont", "religious leader", 1805),
    ("Baha'u'llah", "Iran", "Tehran", "religious leader", 1817),
    ("Laozi", "China", None, "philosopher", None),
    ("Ignatius of Loyola", "Spain", "Azpeitia", "priest", 1491),
    # actors
    ("Meryl Streep", "United States", "Summit", "actress", 1949),
    ("Tom Hanks", "United States", "Concord", "actor", 1956),
    ("Toshiro Mifune", "Japan", "Qingdao", "actor", 1920),
    ("Marcello Mastroianni", "Italy", "Fontana Liri", "actor", 1924),
    ("Penelope Cruz", "Spain", "Alcobendas", "actress", 1974),
    ("Gerard Depardieu", "France", "Chateauroux", "actor", 1948),
    ("Catherine Deneuve", "France", "Paris", "actress", 1943),
    ("Amitabh Bachchan", "India", "Prayagraj", "actor", 1942),
    ("Shah Rukh Khan", "India", "New Delhi", "actor", 1965),
    ("Song Kang-ho", "South Korea", "Gimhae", "actor", 1967),
    ("Gong Li", "China", "Shenyang", "actress", 1965),
    ("Liv Ullmann", "Norway", "Tokyo", "actress", 1938),
    ("Cate Blanchett", "Australia", "Melbourne", "actress", 1969),
    ("Nicole Kidman", "Australia", "Honolulu", "actress", 1967),
    ("Gael Garcia Bernal", "Mexico", "Guadalajara", "actor", 1978),
    ("Leonardo DiCaprio", "United States", "Los Angeles", "actor", 1974),
    ("Marlon Brando", "United States", "Omaha", "actor", 1924),
    ("Al Pacino", "United States", "New York City", "actor", 1940),
    ("Audrey Hepburn", "United Kingdom", "Brussels", "actress", 1929),
    ("Katharine Hepburn", "United States", "Hartford", "actress", 1907),
    ("Daniel Day-Lewis", "United Kingdom", "London", "actor", 1957),
    ("Emma Thompson", "United Kingdom", "London", "actress", 1959),
    ("Mads Mikkelsen", "Denmark", "Copenhagen", "actor", 1965),
    ("Max von Sydow", "Sweden", "Lund", "actor", 1929),
    ("Bruno Ganz", "Switzerland", "Zurich", "actor", 1941),
    ("Isabelle Huppert", "France", "Paris", "actress", 1953),
]

NATIVE_OVERRIDE = {
    "Rabindranath Tagore": "Bengali", "Satyajit Ray": "Bengali", "Jagadish Chandra Bose": "Bengali",
    "Srinivasa Ramanujan": "Tamil", "C. V. Raman": "Tamil", "Sundar Pichai": "Tamil",
    "Satya Nadella": "Telugu", "Mahatma Gandhi": "Gujarati", "Muhammad Ali Jinnah": "Gujarati",
    "Dhirubhai Ambani": "Gujarati", "Jamsetji Tata": "Gujarati", "Nelson Mandela": "Xhosa",
    "Chinua Achebe": "Igbo", "Chimamanda Ngozi Adichie": "Igbo", "Wole Soyinka": "Yoruba",
    "Fela Kuti": "Yoruba", "Ngugi wa Thiong'o": "Kikuyu", "Jomo Kenyatta": "Kikuyu",
    "Wangari Maathai": "Kikuyu", "Sergey Brin": "Russian", "Nikola Tesla": "Serbian",
    "Jensen Huang": "Mandarin Chinese", "Lisa Su": "Mandarin Chinese", "Salman Rushdie": "Urdu",
    "Kazuo Ishiguro": "Japanese", "Sun Yat-sen": "Cantonese", "Wong Kar-wai": "Cantonese",
    "Franz Kafka": "German", "Golda Meir": "Yiddish", "David Ben-Gurion": "Yiddish",
    "Pierre Trudeau": "French", "Denis Villeneuve": "French", "Ignatius of Loyola": "Basque",
    "John Calvin": "French", "Baha'u'llah": "Persian", "Audrey Hepburn": "English",
    "Liv Ullmann": "Norwegian", "Patrick White": "English", "Isabel Allende": "Spanish",
    "Rudolf Diesel": "German", "Freddie Mercury": "English", "Marie Curie": "Polish",
    "J. R. R. Tolkien": "English", "George Orwell": "English", "Elon Musk": "English",
    "Albert Camus": "French", "Italo Calvino": "Italian", "Toshiro Mifune": "Japanese",
    "Nicole Kidman": "English", "Mustafa Kemal Ataturk": "Turkish", "Leopold Mozart": "German",
    "Immanuel Kant": "German", "Sergei Eisenstein": "Russian", "Mikhail Bulgakov": "Russian",
}

# (name, country, headquarters, founder or None, founding year, industry)
COMPANIES = [
    ("Apple", "United States", "Cupertino", "Steve Jobs", 1976, "consumer electronics"),
    ("Microsoft", "United States", "Redmond", "Bill Gates", 1975, "software"),
    ("Google", "United States", "Mountain View", "Larry Page", 1998, "internet services"),
    ("Amazon", "United States", "Seattle", "Jeff Bezos", 1994, "e-commerce"),
    ("Meta Platforms", "United States", "Menlo Park", "Mark Zuckerberg", 2004, "social media"),
    ("Tesla", "United States", "Austin", "Martin Eberhard", 2003, "automotive"),
    ("SpaceX", "United States", "Hawthorne", "Elon Musk", 2002, "aerospace"),
    ("Netflix", "United States", "Los Gatos", "Reed Hastings", 1997, "streaming media"),
    ("Nvidia", "United States", "Santa Clara", "Jensen Huang", 1993, "semiconductors"),
    ("AMD", "United States", "Santa Clara", "Jerry Sanders", 1969, "semiconductors"),
    ("Intel", "United States", "Santa Clara", "Gordon Moore", 1968, "semiconductors"),
    ("Spotify", "Sweden", "Stockholm", "Daniel Ek", 2006, "streaming media"),
    ("Twitter", "United States", "San Francisco", "Jack Dorsey", 2006, "social media"),
    ("Airbnb", "United States", "San Francisco", "Brian Chesky", 2008, "hospitality"),
    ("Alibaba", "China", "Hangzhou", "Jack Ma", 1999, "e-commerce"),
    ("Tencent", "China", "Shenzhen", "Ma Huateng", 1998, "internet services"),
    ("SoftBank", "Japan", "Tokyo", "Masayoshi Son", 1981, "telecommunications"),
    ("Sony", "Japan", "Tokyo", "Akio Morita", 1946, "consumer electronics"),
    ("Honda", "Japan", "Tokyo", "Soichiro Honda", 1948, "automotive"),
    ("Toyota", "Japan", "Toyota City", "Kiichiro Toyoda", 1937, "automotive"),
    ("Tata Group", "India", "Mumbai", "Jamsetji Tata", 1868, "conglomerate"),
    ("Tata Motors", "India", "Mumbai", "J. R. D. Tata", 1945, "automotive"),
    ("Reliance Industries", "India", "Mumbai", "Dhirubhai Ambani", 1966, "conglomerate"),
    ("IKEA", "Sweden", "Almhult", "Ingvar Kamprad", 1943, "furniture retail"),
    ("Inditex", "Spain", "Arteixo", "Amancio Ortega", 1985, "fashion retail"),
    ("Samsung", "South Korea", "Suwon", "Lee Byung-chul", 1938, "consumer electronics"),
    ("Ford Motor Company", "United States", "Dearborn", "Henry Ford", 1903, "automotive"),
    ("The Walt Disney Company", "United States", "Burbank", "Walt Disney", 1923, "entertainment"),
    ("Ferrari", "Italy", "Maranello", "Enzo Ferrari", 1939, "automotive"),
    ("Lamborghini", "Italy", "Sant'Agata Bolognese", "Ferruccio Lamborghini", 1963, "automotive"),
    ("Fiat", "Italy", "Turin", "Giovanni Agnelli", 1899, "automotive"),
    ("Adidas", "Germany", "Herzogenaurach", "Adolf Dassler", 1949, "sportswear"),
    ("Puma", "Germany", "Herzogenaurach", "Rudolf Dassler", 1948, "sportswear"),
    ("Chanel", "France", "Paris", "Coco Chanel", 1910, "fashion"),
    ("Louis Vuitton", "France", "Paris", "Louis Vuitton", 1854, "fashion"),
    ("Mercedes-Benz", "Germany", "Stuttgart", "Karl Benz", 1926, "automotive"),
    ("Nokia", "Finland", "Espoo", "Fredrik Idestam", 1865, "telecommunications"),
    ("Ericsson", "Sweden", "Stockholm", "Lars Magnus Ericsson", 1876, "telecommunications"),
    ("Volvo", "Sweden", "Gothenburg", "Assar Gabrielsson", 1927, "automotive"),
    ("Philips", "Netherlands", "Amsterdam", "Gerard Philips", 1891, "electronics"),
    ("Heineken", "Netherlands", "Amsterdam", "Gerard Adriaan Heineken", 1864, "brewing"),
    ("Carlsberg", "Denmark", "Copenhagen", "J. C. Jacobsen", 1847, "brewing"),
    ("LEGO", "Denmark", "Billund", "Ole Kirk Christiansen", 1932, "toys"),
    ("Nestle", "Switzerland", "Vevey", "Henri Nestle", 1866, "food processing"),
    ("Rolex", "Switzerland", "Geneva", "Hans Wilsdorf", 1905, "watchmaking"),
    ("Siemens", "Germany", "Munich", "Werner von Siemens", 1847, "engineering"),
    ("Bosch", "Germany", "Gerlingen", "Robert Bosch", 1886, "engineering"),
    ("SAP", "Germany", "Walldorf", "Hasso Plattner", 1972, "software"),
    ("BMW", "Germany", "Munich", "Franz Josef Popp", 1916, "automotive"),
    ("Volkswagen", "Germany", "Wolfsburg", None, 1937, "automotive"),
    ("Porsche", "Germany", "Stuttgart", "Ferdinand Porsche", 1931, "automotive"),
    ("Airbus", "France", "Toulouse", None, 1970, "aerospace"),
    ("Michelin", "France", "Clermont-Ferrand", "Andre Michelin", 1889, "tyre manufacturing"),
    ("L'Oreal", "France", "Clichy", "Eugene Schueller", 1909, "cosmetics"),
    ("Renault", "France", "Boulogne-Billancourt", "Louis Renault", 1899, "automotive"),
    ("Unilever", "United Kingdom", "London", "William Lever", 1929, "consumer goods"),
    ("Rolls-Royce", "United Kingdom", "London", "Charles Rolls", 1906, "engineering"),
    ("BP", "United Kingdom", "London", "William Knox D'Arcy", 1909, "oil and gas"),
    ("HSBC", "United Kingdom", "London", "Thomas Sutherland", 1865, "banking"),
    ("Vodafone", "United Kingdom", "Newbury", None, 1991, "telecommunications"),
    ("Burberry", "United Kingdom", "London", "Thomas Burberry", 1856, "fashion"),
    ("Guinness", "Ireland", "Dublin", "Arthur Guinness", 1759, "brewing"),
    ("Ryanair", "Ireland", "Swords", "Tony Ryan", 1984, "aviation"),
    ("Banco Santander", "Spain", "Santander", None, 1857, "banking"),
    ("Telefonica", "Spain", "Madrid", None, 1924, "telecommunications"),
    ("Gazprom", "Russia", "Saint Petersburg", None, 1989, "oil and gas"),
    ("Yandex", "Russia", "Moscow", "Arkady Volozh", 1997, "internet services"),
    ("Kaspersky Lab", "Russia", "Moscow", "Eugene Kaspersky", 1997, "cybersecurity"),
    ("Huawei", "China", "Shenzhen", "Ren Zhengfei", 1987, "telecommunications"),
    ("Xiaomi", "China", "Beijing", "Lei Jun", 2010, "consumer electronics"),
    ("Baidu", "China", "Beijing", "Robin Li", 2000, "internet services"),
    ("BYD", "China", "Shenzhen", "Wang Chuanfu", 1995, "automotive"),
    ("Lenovo", "China", "Beijing", "Liu Chuanzhi", 1984, "computer hardware"),
    ("Hyundai Motor Company", "South Korea", "Seoul", "Chung Ju-yung", 1967, "automotive"),
    ("Hyundai Heavy Industries", "South Korea", "Ulsan", "Chung Ju-yung", 1972, "shipbuilding"),
    ("LG Corporation", "South Korea", "Seoul", "Koo In-hwoi", 1947, "electronics"),
    ("Nintendo", "Japan", "Kyoto", "Fusajiro Yamauchi", 1889, "video games"),
    ("Panasonic", "Japan", "Osaka", "Konosuke Matsushita", 1918, "electronics"),
    ("Canon", "Japan", "Tokyo", "Takeshi Mitarai", 1937, "imaging"),
    ("Infosys", "India", "Bengaluru", "N. R. Narayana Murthy", 1981, "IT services"),
    ("Wipro", "India", "Bengaluru", "M. H. Hasham Premji", 1945, "IT services"),
    ("Flipkart", "India", "Bengaluru", "Sachin Bansal", 2007, "e-commerce"),
    ("Embraer", "Brazil", "Sao Jose dos Campos", None, 1969, "aerospace"),
    ("Petrobras", "Brazil", "Rio de Janeiro", None, 1953, "oil and gas"),
    ("Natura", "Brazil", "Sao Paulo", "Antonio Luiz Seabra", 1969, "cosmetics"),
    ("MercadoLibre", "Argentina", "Buenos Aires", "Marcos Galperin", 1999, "e-commerce"),
    ("Grupo Bimbo", "Mexico", "Mexico City", "Lorenzo Servitje", 1945, "food processing"),
    ("Cemex", "Mexico", "Monterrey", None, 1906, "building materials"),
    ("Shopify", "Canada", "Ottawa", "Tobias Lutke", 2006, "e-commerce"),
    ("BlackBerry", "Canada", "Waterloo", "Mike Lazaridis", 1984, "software"),
    ("Bombardier", "Canada", "Montreal", "Joseph-Armand Bombardier", 1942, "aerospace"),
    ("Atlassian", "Australia", "Sydney", "Mike Cannon-Brookes", 2002, "software"),
    ("Qantas", "Australia", "Sydney", "Hudson Fysh", 1920, "aviation"),
    ("Canva", "Australia", "Sydney", "Melanie Perkins", 2013, "software"),
    ("Saudi Aramco", "Saudi Arabia", "Dhahran", None, 1933, "oil and gas"),
    ("Turkish Airlines", "Turkey", "Istanbul", None, 1933, "aviation"),
    ("Ethiopian Airlines", "Ethiopia", "Addis Ababa", None, 1945, "aviation"),
    ("Safaricom", "Kenya", "Nairobi", None, 1997, "telecommunications"),
    ("MTN Group", "South Africa", "Johannesburg", None, 1994, "telecommunications"),
    ("Dangote Group", "Nigeria", "Lagos", "Aliko Dangote", 1981, "conglomerate"),
    ("Naspers", "South Africa", "Cape Town", None, 1915, "media"),
    ("Teva Pharmaceutical", "Israel", "Tel Aviv", None, 1901, "pharmaceuticals"),
    ("Check Point", "Israel", "Tel Aviv", "Gil Shwed", 1993, "cybersecurity"),
    ("Coca-Cola", "United States", "Atlanta", "Asa Griggs Candler", 1892, "beverages"),
    ("PepsiCo", "United States", "Purchase", None, 1965, "beverages"),
    ("Boeing", "United States", "Arlington", "William Boeing", 1916, "aerospace"),
    ("Nike", "United States", "Beaverton", "Phil Knight", 1964, "sportswear"),
    ("Starbucks", "United States", "Seattle", "Jerry Baldwin", 1971, "coffeehouses"),
    ("McDonald's", "United States", "Chicago", "Ray Kroc", 1955, "fast food"),
    ("Walmart", "United States", "Bentonville", "Sam Walton", 1962, "retail"),
    ("IBM", "United States", "Armonk", "Charles Ranlett Flint", 1911, "information technology"),
    ("Oracle", "United States", "Austin", "Larry Ellison", 1977, "software"),
    ("Adobe", "United States", "San Jose", "John Warnock", 1982, "software"),
    ("Uber", "United States", "San Francisco", "Travis Kalanick", 2009, "ride-hailing"),
    ("OpenAI", "United States", "San Francisco", "Sam Altman", 2015, "artificial intelligence"),
]

# (product, maker, launch year)
PRODUCTS = [
    ("iPhone", "Apple", 2007), ("iPad", "Apple", 2010), ("Macintosh", "Apple", 1984), ("Apple Watch", "Apple", 2015),
    ("Windows", "Microsoft", 1985), ("Xbox", "Microsoft", 2001), ("Microsoft Office", "Microsoft", 1990),
    ("Android", "Google", 2008), ("Chrome", "Google", 2008), ("Pixel", "Google", 2016),
    ("Kindle", "Amazon", 2007), ("Echo", "Amazon", 2014), ("PlayStation", "Sony", 1994), ("Walkman", "Sony", 1979),
    ("Model S", "Tesla", 2012), ("Model T", "Ford Motor Company", 1908), ("Mustang", "Ford Motor Company", 1964),
    ("Civic", "Honda", 1972), ("Corolla", "Toyota", 1966), ("Prius", "Toyota", 1997),
    ("Galaxy S", "Samsung", 2010), ("Game Boy", "Nintendo", 1989), ("Nintendo Switch", "Nintendo", 2017),
    ("Wii", "Nintendo", 2006), ("Beetle", "Volkswagen", 1938), ("Golf", "Volkswagen", 1974),
    ("Porsche 911", "Porsche", 1964), ("Testarossa", "Ferrari", 1984), ("Countach", "Lamborghini", 1974),
    ("Fiat 500", "Fiat", 1957), ("Nokia 3310", "Nokia", 2000), ("BlackBerry Bold", "BlackBerry", 2008),
    ("Chanel No. 5", "Chanel", 1921), ("Big Mac", "McDonald's", 1967), ("Frappuccino", "Starbucks", 1995),
    ("Air Jordan", "Nike", 1984), ("Adidas Superstar", "Adidas", 1969), ("LEGO Technic", "LEGO", 1977),
    ("Nescafe", "Nestle", 1938), ("Rolex Submariner", "Rolex", 1953), ("Boeing 747", "Boeing", 1969),
    ("Boeing 737", "Boeing", 1967), ("Airbus A380", "Airbus", 2007), ("Airbus A320", "Airbus", 1988),
    ("ThinkPad", "Lenovo", 1992), ("WeChat", "Tencent", 2011), ("QQ", "Tencent", 1999), ("Taobao", "Alibaba", 2003),
    ("Alipay", "Alibaba", 2004), ("GeForce", "Nvidia", 1999), ("Photoshop", "Adobe", 1990),
    ("Oracle Database", "Oracle", 1979), ("Volvo XC90", "Volvo", 2002), ("Pentium", "Intel", 1993),
    ("Ryzen", "AMD", 2017), ("Coke Zero", "Coca-Cola", 2005), ("Pepsi Max", "PepsiCo", 1993),
    ("Hyundai Pony", "Hyundai Motor Company", 1975), ("Redmi", "Xiaomi", 2013), ("Huawei Mate", "Huawei", 2013),
    ("ChatGPT", "OpenAI", 2022),
]

# (title, author, year or None, original language)
BOOKS = [
    ("Hamlet", "William Shakespeare", 1603, "English"), ("Macbeth", "William Shakespeare", 1623, "English"),
    ("Romeo and Juliet", "William Shakespeare", 1597, "English"),
    ("Pride and Prejudice", "Jane Austen", 1813, "English"), ("Emma", "Jane Austen", 1815, "English"),
    ("Sense and Sensibility", "Jane Austen", 1811, "English"),
    ("Oliver Twist", "Charles Dickens", 1838, "English"), ("Great Expectations", "Charles Dickens", 1861, "English"),
    ("A Tale of Two Cities", "Charles Dickens", 1859, "English"),
    ("Nineteen Eighty-Four", "George Orwell", 1949, "English"), ("Animal Farm", "George Orwell", 1945, "English"),
    ("Mrs Dalloway", "Virginia Woolf", 1925, "English"), ("To the Lighthouse", "Virginia Woolf", 1927, "English"),
    ("Harry Potter and the Philosopher's Stone", "J. K. Rowling", 1997, "English"),
    ("Harry Potter and the Chamber of Secrets", "J. K. Rowling", 1998, "English"),
    ("The Hobbit", "J. R. R. Tolkien", 1937, "English"), ("The Lord of the Rings", "J. R. R. Tolkien", 1954, "English"),
    ("War and Peace", "Leo Tolstoy", 1869, "Russian"), ("Anna Karenina", "Leo Tolstoy", 1878, "Russian"),
    ("Crime and Punishment", "Fyodor Dostoevsky", 1866, "Russian"),
    ("The Brothers Karamazov", "Fyodor Dostoevsky", 1880, "Russian"), ("The Idiot", "Fyodor Dostoevsky", 1869, "Russian"),
    ("The Cherry Orchard", "Anton Chekhov", 1904, "Russian"), ("The Seagull", "Anton Chekhov", 1896, "Russian"),
    ("Les Miserables", "Victor Hugo", 1862, "French"), ("The Hunchback of Notre-Dame", "Victor Hugo", 1831, "French"),
    ("The Stranger", "Albert Camus", 1942, "French"), ("The Plague", "Albert Camus", 1947, "French"),
    ("Madame Bovary", "Gustave Flaubert", 1857, "French"), ("In Search of Lost Time", "Marcel Proust", 1913, "French"),
    ("Faust", "Johann Wolfgang von Goethe", 1808, "German"),
    ("The Sorrows of Young Werther", "Johann Wolfgang von Goethe", 1774, "German"),
    ("The Trial", "Franz Kafka", 1925, "German"), ("The Metamorphosis", "Franz Kafka", 1915, "German"),
    ("The Magic Mountain", "Thomas Mann", 1924, "German"), ("Buddenbrooks", "Thomas Mann", 1901, "German"),
    ("Professor Unrat", "Heinrich Mann", 1905, "German"),
    ("Don Quixote", "Miguel de Cervantes", 1605, "Spanish"),
    ("One Hundred Years of Solitude", "Gabriel Garcia Marquez", 1967, "Spanish"),
    ("Love in the Time of Cholera", "Gabriel Garcia Marquez", 1985, "Spanish"),
    ("Ficciones", "Jorge Luis Borges", 1944, "Spanish"),
    ("Twenty Love Poems and a Song of Despair", "Pablo Neruda", 1924, "Spanish"),
    ("The House of the Spirits", "Isabel Allende", 1982, "Spanish"),
    ("The Time of the Hero", "Mario Vargas Llosa", 1963, "Spanish"),
    ("The Labyrinth of Solitude", "Octavio Paz", 1950, "Spanish"),
    ("Divine Comedy", "Dante Alighieri", 1320, "Italian"), ("The Name of the Rose", "Umberto Eco", 1980, "Italian"),
    ("Invisible Cities", "Italo Calvino", 1972, "Italian"),
    ("Norwegian Wood", "Haruki Murakami", 1987, "Japanese"), ("Kafka on the Shore", "Haruki Murakami", 2002, "Japanese"),
    ("The Temple of the Golden Pavilion", "Yukio Mishima", 1956, "Japanese"),
    ("The Remains of the Day", "Kazuo Ishiguro", 1989, "English"), ("Never Let Me Go", "Kazuo Ishiguro", 2005, "English"),
    ("Gitanjali", "Rabindranath Tagore", 1910, "Bengali"), ("Midnight's Children", "Salman Rushdie", 1981, "English"),
    ("The God of Small Things", "Arundhati Roy", 1997, "English"),
    ("Things Fall Apart", "Chinua Achebe", 1958, "English"),
    ("Death and the King's Horseman", "Wole Soyinka", 1975, "English"),
    ("Half of a Yellow Sun", "Chimamanda Ngozi Adichie", 2006, "English"),
    ("Petals of Blood", "Ngugi wa Thiong'o", 1977, "English"),
    ("Palace Walk", "Naguib Mahfouz", 1956, "Arabic"),
    ("My Name Is Red", "Orhan Pamuk", 1998, "Turkish"), ("Snow", "Orhan Pamuk", 2002, "Turkish"),
    ("Adventures of Huckleberry Finn", "Mark Twain", 1884, "English"),
    ("The Adventures of Tom Sawyer", "Mark Twain", 1876, "English"),
    ("The Old Man and the Sea", "Ernest Hemingway", 1952, "English"),
    ("A Farewell to Arms", "Ernest Hemingway", 1929, "English"),
    ("Beloved", "Toni Morrison", 1987, "English"), ("The Great Gatsby", "F. Scott Fitzgerald", 1925, "English"),
    ("To Kill a Mockingbird", "Harper Lee", 1960, "English"),
    ("The Handmaid's Tale", "Margaret Atwood", 1985, "English"), ("Runaway", "Alice Munro", 2004, "English"),
    ("Ulysses", "James Joyce", 1922, "English"), ("Dubliners", "James Joyce", 1914, "English"),
    ("The Picture of Dorian Gray", "Oscar Wilde", 1890, "English"),
    ("Waiting for Godot", "Samuel Beckett", 1953, "French"),
    ("A Doll's House", "Henrik Ibsen", 1879, "Norwegian"),
    ("Pippi Longstocking", "Astrid Lindgren", 1945, "Swedish"),
    ("The Little Mermaid", "Hans Christian Andersen", 1837, "Danish"),
    ("The Alchemist", "Paulo Coelho", 1988, "Portuguese"),
    ("Dona Flor and Her Two Husbands", "Jorge Amado", 1966, "Portuguese"),
    ("Zorba the Greek", "Nikos Kazantzakis", 1946, "Greek"),
    ("The Master and Margarita", "Mikhail Bulgakov", 1967, "Russian"),
    ("A Madman's Diary", "Lu Xun", 1918, "Mandarin Chinese"), ("Red Sorghum", "Mo Yan", 1986, "Mandarin Chinese"),
    ("Voss", "Patrick White", 1957, "English"),
    ("On the Origin of Species", "Charles Darwin", 1859, "English"),
    ("Philosophiae Naturalis Principia Mathematica", "Isaac Newton", 1687, "Latin"),
    ("A Brief History of Time", "Stephen Hawking", 1988, "English"),
    ("Critique of Pure Reason", "Immanuel Kant", 1781, "German"),
    ("Thus Spoke Zarathustra", "Friedrich Nietzsche", 1883, "German"),
    ("Das Kapital", "Karl Marx", 1867, "German"), ("Being and Nothingness", "Jean-Paul Sartre", 1943, "French"),
    ("The Second Sex", "Simone de Beauvoir", 1949, "French"),
    ("Discourse on the Method", "Rene Descartes", 1637, "French"),
    ("Either/Or", "Soren Kierkegaard", 1843, "Danish"), ("Ethics", "Baruch Spinoza", 1677, "Latin"),
    ("The Republic", "Plato", None, "Ancient Greek"), ("Nicomachean Ethics", "Aristotle", None, "Ancient Greek"),
    ("Analects", "Confucius", None, "Classical Chinese"),
]

# (title, director, year, country, language, lead actor)
FILMS = [
    ("Jaws", "Steven Spielberg", 1975, "United States", "English", "Roy Scheider"),
    ("Schindler's List", "Steven Spielberg", 1993, "United States", "English", "Liam Neeson"),
    ("E.T. the Extra-Terrestrial", "Steven Spielberg", 1982, "United States", "English", "Henry Thomas"),
    ("Saving Private Ryan", "Steven Spielberg", 1998, "United States", "English", "Tom Hanks"),
    ("Taxi Driver", "Martin Scorsese", 1976, "United States", "English", "Robert De Niro"),
    ("The Departed", "Martin Scorsese", 2006, "United States", "English", "Leonardo DiCaprio"),
    ("The Wolf of Wall Street", "Martin Scorsese", 2013, "United States", "English", "Leonardo DiCaprio"),
    ("2001: A Space Odyssey", "Stanley Kubrick", 1968, "United Kingdom", "English", "Keir Dullea"),
    ("The Shining", "Stanley Kubrick", 1980, "United Kingdom", "English", "Jack Nicholson"),
    ("Psycho", "Alfred Hitchcock", 1960, "United States", "English", "Anthony Perkins"),
    ("Vertigo", "Alfred Hitchcock", 1958, "United States", "English", "James Stewart"),
    ("Inception", "Christopher Nolan", 2010, "United States", "English", "Leonardo DiCaprio"),
    ("Interstellar", "Christopher Nolan", 2014, "United States", "English", "Matthew McConaughey"),
    ("Oppenheimer", "Christopher Nolan", 2023, "United States", "English", "Cillian Murphy"),
    ("Seven Samurai", "Akira Kurosawa", 1954, "Japan", "Japanese", "Toshiro Mifune"),
    ("Rashomon", "Akira Kurosawa", 1950, "Japan", "Japanese", "Toshiro Mifune"),
    ("Spirited Away", "Hayao Miyazaki", 2001, "Japan", "Japanese", "Rumi Hiiragi"),
    ("My Neighbor Totoro", "Hayao Miyazaki", 1988, "Japan", "Japanese", "Noriko Hidaka"),
    ("La Dolce Vita", "Federico Fellini", 1960, "Italy", "Italian", "Marcello Mastroianni"),
    ("8 1/2", "Federico Fellini", 1963, "Italy", "Italian", "Marcello Mastroianni"),
    ("The Seventh Seal", "Ingmar Bergman", 1957, "Sweden", "Swedish", "Max von Sydow"),
    ("Persona", "Ingmar Bergman", 1966, "Sweden", "Swedish", "Liv Ullmann"),
    ("Pather Panchali", "Satyajit Ray", 1955, "India", "Bengali", "Subir Banerjee"),
    ("Volver", "Pedro Almodovar", 2006, "Spain", "Spanish", "Penelope Cruz"),
    ("All About My Mother", "Pedro Almodovar", 1999, "Spain", "Spanish", "Cecilia Roth"),
    ("Pan's Labyrinth", "Guillermo del Toro", 2006, "Mexico", "Spanish", "Ivana Baquero"),
    ("The Shape of Water", "Guillermo del Toro", 2017, "United States", "English", "Sally Hawkins"),
    ("Roma", "Alfonso Cuaron", 2018, "Mexico", "Spanish", "Yalitza Aparicio"),
    ("Y Tu Mama Tambien", "Alfonso Cuaron", 2001, "Mexico", "Spanish", "Gael Garcia Bernal"),
    ("Gravity", "Alfonso Cuaron", 2013, "United States", "English", "Sandra Bullock"),
    ("Parasite", "Bong Joon-ho", 2019, "South Korea", "Korean", "Song Kang-ho"),
    ("Memories of Murder", "Bong Joon-ho", 2003, "South Korea", "Korean", "Song Kang-ho"),
    ("Oldboy", "Park Chan-wook", 2003, "South Korea", "Korean", "Choi Min-sik"),
    ("In the Mood for Love", "Wong Kar-wai", 2000, "China", "Cantonese", "Tony Leung"),
    ("Raise the Red Lantern", "Zhang Yimou", 1991, "China", "Mandarin Chinese", "Gong Li"),
    ("Hero", "Zhang Yimou", 2002, "China", "Mandarin Chinese", "Jet Li"),
    ("Breathless", "Jean-Luc Godard", 1960, "France", "French", "Jean-Paul Belmondo"),
    ("The 400 Blows", "Francois Truffaut", 1959, "France", "French", "Jean-Pierre Leaud"),
    ("Metropolis", "Fritz Lang", 1927, "Germany", "German", "Brigitte Helm"),
    ("Fitzcarraldo", "Werner Herzog", 1982, "Germany", "German", "Klaus Kinski"),
    ("The Fellowship of the Ring", "Peter Jackson", 2001, "New Zealand", "English", "Elijah Wood"),
    ("Titanic", "James Cameron", 1997, "United States", "English", "Leonardo DiCaprio"),
    ("Avatar", "James Cameron", 2009, "United States", "English", "Sam Worthington"),
    ("The Godfather", "Francis Ford Coppola", 1972, "United States", "English", "Marlon Brando"),
    ("Apocalypse Now", "Francis Ford Coppola", 1979, "United States", "English", "Martin Sheen"),
    ("Lost in Translation", "Sofia Coppola", 2003, "United States", "English", "Bill Murray"),
    ("Pulp Fiction", "Quentin Tarantino", 1994, "United States", "English", "John Travolta"),
    ("Alien", "Ridley Scott", 1979, "United Kingdom", "English", "Sigourney Weaver"),
    ("Gladiator", "Ridley Scott", 2000, "United States", "English", "Russell Crowe"),
    ("Top Gun", "Tony Scott", 1986, "United States", "English", "Tom Cruise"),
    ("Solaris", "Andrei Tarkovsky", 1972, "Russia", "Russian", "Donatas Banionis"),
    ("Stalker", "Andrei Tarkovsky", 1979, "Russia", "Russian", "Alexander Kaidanovsky"),
    ("Battleship Potemkin", "Sergei Eisenstein", 1925, "Russia", "Russian", "Aleksandr Antonov"),
    ("Taste of Cherry", "Abbas Kiarostami", 1997, "Iran", "Persian", "Homayoun Ershadi"),
    ("Arrival", "Denis Villeneuve", 2016, "United States", "English", "Amy Adams"),
    ("Dune", "Denis Villeneuve", 2021, "United States", "English", "Timothee Chalamet"),
    ("Lady Bird", "Greta Gerwig", 2017, "United States", "English", "Saoirse Ronan"),
    ("Barbie", "Greta Gerwig", 2023, "United States", "English", "Margot Robbie"),
    ("The Hurt Locker", "Kathryn Bigelow", 2008, "United States", "English", "Jeremy Renner"),
    ("Forrest Gump", "Robert Zemeckis", 1994, "United States", "English", "Tom Hanks"),
    ("Dilwale Dulhania Le Jayenge", "Aditya Chopra", 1995, "India", "Hindi", "Shah Rukh Khan"),
    ("Sholay", "Ramesh Sippy", 1975, "India", "Hindi", "Amitabh Bachchan"),
    ("The Piano", "Jane Campion", 1993, "New Zealand", "English", "Holly Hunter"),
    ("Babette's Feast", "Gabriel Axel", 1987, "Denmark", "Danish", "Stephane Audran"),
    ("The Hunt", "Thomas Vinterberg", 2012, "Denmark", "Danish", "Mads Mikkelsen"),
    ("Downfall", "Oliver Hirschbiegel", 2004, "Germany", "German", "Bruno Ganz"),
    ("Amelie", "Jean-Pierre Jeunet", 2001, "France", "French", "Audrey Tautou"),
    ("Cinema Paradiso", "Giuseppe Tornatore", 1988, "Italy", "Italian", "Philippe Noiret"),
    ("City of God", "Fernando Meirelles", 2002, "Brazil", "Portuguese", "Alexandre Rodrigues"),
    ("The Secret in Their Eyes", "Juan Jose Campanella", 2009, "Argentina", "Spanish", "Ricardo Darin"),
    ("Elle", "Paul Verhoeven", 2016, "France", "French", "Isabelle Huppert"),
    ("Belle de Jour", "Luis Bunuel", 1967, "France", "French", "Catherine Deneuve"),
    ("Cyrano de Bergerac", "Jean-Paul Rappeneau", 1990, "France", "French", "Gerard Depardieu"),
    ("Roman Holiday", "William Wyler", 1953, "United States", "English", "Audrey Hepburn"),
    ("The African Queen", "John Huston", 1951, "United States", "English", "Katharine Hepburn"),
    ("Blue Jasmine", "Woody Allen", 2013, "United States", "English", "Cate Blanchett"),
    ("Moulin Rouge!", "Baz Luhrmann", 2001, "Australia", "English", "Nicole Kidman"),
    ("Sophie's Choice", "Alan J. Pakula", 1982, "United States", "English", "Meryl Streep"),
    ("There Will Be Blood", "Paul Thomas Anderson", 2007, "United States", "English", "Daniel Day-Lewis"),
    ("Scarface", "Brian De Palma", 1983, "United States", "English", "Al Pacino"),
]

# (band, city formed, genre, lead singer)
BANDS = [
    ("Queen", "London", "rock", "Freddie Mercury"), ("The Beatles", "Liverpool", "rock", "John Lennon"),
    ("The Rolling Stones", "London", "rock", "Mick Jagger"), ("U2", "Dublin", "rock", "Bono"),
    ("Bob Marley and the Wailers", "Kingston", "reggae", "Bob Marley"),
    ("The Sugarcubes", "Reykjavik", "alternative rock", "Bjork"),
    ("Nirvana", "Aberdeen, Washington", "grunge", "Kurt Cobain"), ("Foo Fighters", "Seattle", "rock", "Dave Grohl"),
    ("Radiohead", "Abingdon", "alternative rock", "Thom Yorke"), ("Coldplay", "London", "pop rock", "Chris Martin"),
    ("ABBA", "Stockholm", "pop", "Agnetha Faltskog"), ("Africa 70", "Lagos", "afrobeat", "Fela Kuti"),
    ("Metallica", "Los Angeles", "heavy metal", "James Hetfield"), ("Led Zeppelin", "London", "hard rock", "Robert Plant"),
    ("Pink Floyd", "London", "progressive rock", "Roger Waters"), ("The Doors", "Los Angeles", "rock", "Jim Morrison"),
    ("AC/DC", "Sydney", "hard rock", "Brian Johnson"), ("Rammstein", "Berlin", "industrial metal", "Till Lindemann"),
    ("Kraftwerk", "Dusseldorf", "electronic", "Ralf Hutter"), ("a-ha", "Oslo", "synth-pop", "Morten Harket"),
    ("Roxette", "Halmstad", "pop", "Marie Fredriksson"),
    ("The Cranberries", "Limerick", "alternative rock", "Dolores O'Riordan"),
    ("Arctic Monkeys", "Sheffield", "indie rock", "Alex Turner"), ("Oasis", "Manchester", "britpop", "Liam Gallagher"),
    ("The Smiths", "Manchester", "indie rock", "Morrissey"), ("The Stone Roses", "Manchester", "indie rock", "Ian Brown"),
    ("Joy Division", "Salford", "post-punk", "Ian Curtis"), ("The Cure", "Crawley", "post-punk", "Robert Smith"),
    ("Depeche Mode", "Basildon", "synth-pop", "Dave Gahan"), ("Blur", "London", "britpop", "Damon Albarn"),
    ("BTS", "Seoul", "K-pop", "RM"), ("Soda Stereo", "Buenos Aires", "rock", "Gustavo Cerati"),
    ("Mana", "Guadalajara", "pop rock", "Fher Olvera"),
    ("Cafe Tacvba", "Mexico City", "alternative rock", "Ruben Albarran"),
    ("Os Mutantes", "Sao Paulo", "psychedelic rock", "Rita Lee"),
    ("Sepultura", "Belo Horizonte", "thrash metal", "Max Cavalera"),
    ("Midnight Oil", "Sydney", "rock", "Peter Garrett"), ("INXS", "Sydney", "rock", "Michael Hutchence"),
    ("Crowded House", "Melbourne", "pop rock", "Neil Finn"), ("Nightwish", "Kitee", "symphonic metal", "Tarja Turunen"),
    ("Sigur Ros", "Reykjavik", "post-rock", "Jonsi"), ("The Police", "London", "rock", "Sting"),
    ("Red Hot Chili Peppers", "Los Angeles", "funk rock", "Anthony Kiedis"),
    ("R.E.M.", "Athens, Georgia", "alternative rock", "Michael Stipe"),
    ("The Killers", "Las Vegas", "rock", "Brandon Flowers"), ("Pearl Jam", "Seattle", "grunge", "Eddie Vedder"),
    ("Talking Heads", "New York City", "new wave", "David Byrne"), ("Ramones", "New York City", "punk rock", "Joey Ramone"),
    ("Scorpions", "Hanover", "hard rock", "Klaus Meine"),
]

LABELS = ["Columbia Records", "EMI", "Parlophone", "Island Records", "Atlantic Records", "Sub Pop",
          "Capitol Records", "Virgin Records", "Geffen Records", "Warner Records", "XL Recordings",
          "Rough Trade", "Factory Records", "Polydor", "Decca Records", "Mute Records", "Elektra Records",
          "Epic Records", "Interscope Records", "Universal Music"]

# (team, home city, sport, league)
TEAMS = [
    ("Real Madrid", "Madrid", "football", "La Liga"), ("FC Barcelona", "Barcelona", "football", "La Liga"),
    ("Atletico Madrid", "Madrid", "football", "La Liga"), ("Sevilla FC", "Seville", "football", "La Liga"),
    ("Manchester United", "Manchester", "football", "the Premier League"),
    ("Manchester City", "Manchester", "football", "the Premier League"),
    ("Liverpool FC", "Liverpool", "football", "the Premier League"), ("Arsenal", "London", "football", "the Premier League"),
    ("Chelsea", "London", "football", "the Premier League"), ("Bayern Munich", "Munich", "football", "the Bundesliga"),
    ("Borussia Dortmund", "Dortmund", "football", "the Bundesliga"), ("Juventus", "Turin", "football", "Serie A"),
    ("AC Milan", "Milan", "football", "Serie A"), ("Inter Milan", "Milan", "football", "Serie A"),
    ("SSC Napoli", "Naples", "football", "Serie A"), ("Paris Saint-Germain", "Paris", "football", "Ligue 1"),
    ("Olympique de Marseille", "Marseille", "football", "Ligue 1"), ("Ajax", "Amsterdam", "football", "the Eredivisie"),
    ("PSV Eindhoven", "Eindhoven", "football", "the Eredivisie"), ("Benfica", "Lisbon", "football", "the Primeira Liga"),
    ("FC Porto", "Porto", "football", "the Primeira Liga"), ("Celtic", "Glasgow", "football", "the Scottish Premiership"),
    ("Rangers", "Glasgow", "football", "the Scottish Premiership"), ("Galatasaray", "Istanbul", "football", "the Super Lig"),
    ("Boca Juniors", "Buenos Aires", "football", "the Argentine Primera Division"),
    ("River Plate", "Buenos Aires", "football", "the Argentine Primera Division"),
    ("Flamengo", "Rio de Janeiro", "football", "the Campeonato Brasileiro"),
    ("Santos FC", "Santos", "football", "the Campeonato Brasileiro"),
    ("Corinthians", "Sao Paulo", "football", "the Campeonato Brasileiro"),
    ("Al Ahly", "Cairo", "football", "the Egyptian Premier League"),
    ("Los Angeles Lakers", "Los Angeles", "basketball", "the NBA"), ("Boston Celtics", "Boston", "basketball", "the NBA"),
    ("Chicago Bulls", "Chicago", "basketball", "the NBA"), ("Golden State Warriors", "San Francisco", "basketball", "the NBA"),
    ("New York Yankees", "New York City", "baseball", "Major League Baseball"),
    ("Los Angeles Dodgers", "Los Angeles", "baseball", "Major League Baseball"),
    ("Boston Red Sox", "Boston", "baseball", "Major League Baseball"),
    ("Green Bay Packers", "Green Bay", "American football", "the NFL"),
    ("New England Patriots", "Foxborough", "American football", "the NFL"),
    ("Dallas Cowboys", "Arlington", "American football", "the NFL"),
    ("Montreal Canadiens", "Montreal", "ice hockey", "the NHL"), ("Toronto Maple Leafs", "Toronto", "ice hockey", "the NHL"),
    ("Yomiuri Giants", "Tokyo", "baseball", "Nippon Professional Baseball"),
    ("Hanshin Tigers", "Nishinomiya", "baseball", "Nippon Professional Baseball"),
    ("Mumbai Indians", "Mumbai", "cricket", "the Indian Premier League"),
    ("Chennai Super Kings", "Chennai", "cricket", "the Indian Premier League"),
    ("Leinster Rugby", "Dublin", "rugby union", "the United Rugby Championship"),
    ("Stade Toulousain", "Toulouse", "rugby union", "the Top 14"),
]

# (university, city, founding year)
UNIS = [
    ("University of Oxford", "Oxford", 1096), ("University of Cambridge", "Cambridge", 1209),
    ("Imperial College London", "London", 1907), ("University of Edinburgh", "Edinburgh", 1583),
    ("Harvard University", "Cambridge, Massachusetts", 1636),
    ("Massachusetts Institute of Technology", "Cambridge, Massachusetts", 1861),
    ("Stanford University", "Stanford", 1885), ("Yale University", "New Haven", 1701),
    ("Princeton University", "Princeton", 1746), ("Columbia University", "New York City", 1754),
    ("University of Chicago", "Chicago", 1890), ("University of California, Berkeley", "Berkeley", 1868),
    ("California Institute of Technology", "Pasadena", 1891), ("Ecole Polytechnique", "Palaiseau", 1794),
    ("Ecole Normale Superieure", "Paris", 1794), ("Heidelberg University", "Heidelberg", 1386),
    ("Ludwig Maximilian University of Munich", "Munich", 1472), ("Humboldt University of Berlin", "Berlin", 1809),
    ("ETH Zurich", "Zurich", 1855), ("University of Zurich", "Zurich", 1833),
    ("University of Bologna", "Bologna", 1088), ("Sapienza University of Rome", "Rome", 1303),
    ("University of Padua", "Padua", 1222), ("University of Salamanca", "Salamanca", 1218),
    ("Complutense University of Madrid", "Madrid", 1499), ("University of Coimbra", "Coimbra", 1290),
    ("Leiden University", "Leiden", 1575), ("University of Amsterdam", "Amsterdam", 1632),
    ("KU Leuven", "Leuven", 1425), ("Uppsala University", "Uppsala", 1477), ("Lund University", "Lund", 1666),
    ("University of Copenhagen", "Copenhagen", 1479), ("University of Oslo", "Oslo", 1811),
    ("University of Helsinki", "Helsinki", 1640), ("Charles University", "Prague", 1348),
    ("Jagiellonian University", "Krakow", 1364), ("University of Vienna", "Vienna", 1365),
    ("Trinity College Dublin", "Dublin", 1592), ("Moscow State University", "Moscow", 1755),
    ("Saint Petersburg State University", "Saint Petersburg", 1724), ("University of Tokyo", "Tokyo", 1877),
    ("Kyoto University", "Kyoto", 1897), ("Seoul National University", "Seoul", 1946),
    ("Peking University", "Beijing", 1898), ("Tsinghua University", "Beijing", 1911),
    ("Fudan University", "Shanghai", 1905), ("National Taiwan University", "Taipei", 1928),
    ("IIT Bombay", "Mumbai", 1958), ("University of Calcutta", "Kolkata", 1857),
    ("University of Cape Town", "Cape Town", 1829), ("University of Nairobi", "Nairobi", 1956),
    ("Cairo University", "Cairo", 1908), ("Al-Azhar University", "Cairo", 970), ("University of Lagos", "Lagos", 1962),
    ("Hebrew University of Jerusalem", "Jerusalem", 1918), ("University of Tehran", "Tehran", 1934),
    ("National Autonomous University of Mexico", "Mexico City", 1910), ("University of Sao Paulo", "Sao Paulo", 1934),
    ("University of Buenos Aires", "Buenos Aires", 1821), ("University of Chile", "Santiago", 1842),
    ("University of Toronto", "Toronto", 1827), ("McGill University", "Montreal", 1821),
    ("University of Melbourne", "Melbourne", 1853), ("University of Sydney", "Sydney", 1850),
    ("Australian National University", "Canberra", 1946), ("University of Auckland", "Auckland", 1883),
]

# (language, family, script)
LANGS = [
    ("English", "Indo-European", "Latin"), ("French", "Indo-European", "Latin"), ("German", "Indo-European", "Latin"),
    ("Spanish", "Indo-European", "Latin"), ("Portuguese", "Indo-European", "Latin"), ("Italian", "Indo-European", "Latin"),
    ("Dutch", "Indo-European", "Latin"), ("Swedish", "Indo-European", "Latin"), ("Norwegian", "Indo-European", "Latin"),
    ("Danish", "Indo-European", "Latin"), ("Icelandic", "Indo-European", "Latin"), ("Polish", "Indo-European", "Latin"),
    ("Czech", "Indo-European", "Latin"), ("Russian", "Indo-European", "Cyrillic"),
    ("Ukrainian", "Indo-European", "Cyrillic"), ("Serbian", "Indo-European", "Cyrillic"),
    ("Croatian", "Indo-European", "Latin"), ("Greek", "Indo-European", "Greek"), ("Ancient Greek", "Indo-European", "Greek"),
    ("Latin", "Indo-European", "Latin"), ("Hindi", "Indo-European", "Devanagari"), ("Bengali", "Indo-European", "Bengali"),
    ("Gujarati", "Indo-European", "Gujarati"), ("Urdu", "Indo-European", "Arabic"), ("Persian", "Indo-European", "Arabic"),
    ("Nepali", "Indo-European", "Devanagari"), ("Irish", "Indo-European", "Latin"), ("Latvian", "Indo-European", "Latin"),
    ("Romanian", "Indo-European", "Latin"), ("Yiddish", "Indo-European", "Hebrew"),
    ("Finnish", "Uralic", "Latin"), ("Hungarian", "Uralic", "Latin"), ("Turkish", "Turkic", "Latin"),
    ("Kazakh", "Turkic", "Cyrillic"), ("Mongolian", "Mongolic", "Cyrillic"), ("Arabic", "Afroasiatic", "Arabic"),
    ("Hebrew", "Afroasiatic", "Hebrew"), ("Amharic", "Afroasiatic", "Ge'ez"), ("Swahili", "Niger-Congo", "Latin"),
    ("Xhosa", "Niger-Congo", "Latin"), ("Igbo", "Niger-Congo", "Latin"), ("Yoruba", "Niger-Congo", "Latin"),
    ("Kikuyu", "Niger-Congo", "Latin"), ("Mandarin Chinese", "Sino-Tibetan", "Han"), ("Cantonese", "Sino-Tibetan", "Han"),
    ("Classical Chinese", "Sino-Tibetan", "Han"), ("Japanese", "Japonic", "Kanji"), ("Korean", "Koreanic", "Hangul"),
    ("Vietnamese", "Austroasiatic", "Latin"), ("Thai", "Kra-Dai", "Thai"), ("Indonesian", "Austronesian", "Latin"),
    ("Malay", "Austronesian", "Latin"), ("Filipino", "Austronesian", "Latin"), ("Fijian", "Austronesian", "Latin"),
    ("Tamil", "Dravidian", "Tamil"), ("Telugu", "Dravidian", "Telugu"), ("Basque", "Vasconic", "Latin"),
]

# (religion or movement, founder, country of origin, scripture or None)
RELIGIONS = [
    ("Buddhism", "Siddhartha Gautama", "India", "Tripitaka"), ("Jainism", "Mahavira", "India", "Agamas"),
    ("Sikhism", "Guru Nanak", "India", "Guru Granth Sahib"), ("Lutheranism", "Martin Luther", "Germany", "Book of Concord"),
    ("Calvinism", "John Calvin", "Switzerland", "Institutes of the Christian Religion"),
    ("the Baha'i Faith", "Baha'u'llah", "Iran", "Kitab-i-Aqdas"), ("Confucianism", "Confucius", "China", "Analects"),
    ("Taoism", "Laozi", "China", "Tao Te Ching"), ("the Latter Day Saint movement", "Joseph Smith", "United States", "Book of Mormon"),
    ("the Society of Jesus", "Ignatius of Loyola", "Spain", "Spiritual Exercises"),
    ("Zoroastrianism", "Zoroaster", "Iran", "Avesta"),
]

# (invention, inventor, country, year)
INVENTIONS = [
    ("the telephone", "Alexander Graham Bell", "United States", 1876),
    ("the incandescent light bulb", "Thomas Edison", "United States", 1879),
    ("the phonograph", "Thomas Edison", "United States", 1877), ("radio telegraphy", "Guglielmo Marconi", "Italy", 1895),
    ("the electric battery", "Alessandro Volta", "Italy", 1800),
    ("the movable-type printing press", "Johannes Gutenberg", "Germany", 1440),
    ("dynamite", "Alfred Nobel", "Sweden", 1867), ("the World Wide Web", "Tim Berners-Lee", "Switzerland", 1989),
    ("the Linux kernel", "Linus Torvalds", "Finland", 1991), ("the diesel engine", "Rudolf Diesel", "Germany", 1893),
    ("the Benz Patent-Motorwagen", "Karl Benz", "Germany", 1885),
    ("the separate condenser steam engine", "James Watt", "United Kingdom", 1769),
    ("pasteurization", "Louis Pasteur", "France", 1864), ("the periodic table", "Dmitri Mendeleev", "Russia", 1869),
    ("the AC induction motor", "Nikola Tesla", "United States", 1887),
    ("the Celsius temperature scale", "Anders Celsius", "Sweden", 1742),
    ("the Turing machine", "Alan Turing", "United Kingdom", 1936), ("COBOL", "Grace Hopper", "United States", 1959),
    ("the reflecting telescope", "Isaac Newton", "United Kingdom", 1668),
    ("the Analytical Engine", "Charles Babbage", "United Kingdom", 1837),
    ("Morse code", "Samuel Morse", "United States", 1837),
    ("the mechanical television", "John Logie Baird", "United Kingdom", 1926),
    ("the turbojet engine", "Frank Whittle", "United Kingdom", 1937),
    ("the ballpoint pen", "Laszlo Biro", "Hungary", 1938), ("the Rubik's Cube", "Erno Rubik", "Hungary", 1974),
    ("Tetris", "Alexey Pajitnov", "Russia", 1984), ("the QR code", "Masahiro Hara", "Japan", 1994),
    ("instant noodles", "Momofuku Ando", "Japan", 1958), ("Braille", "Louis Braille", "France", 1824),
    ("the stethoscope", "Rene Laennec", "France", 1816), ("the hot air balloon", "Joseph-Michel Montgolfier", "France", 1783),
    ("the Python programming language", "Guido van Rossum", "Netherlands", 1991),
    ("the C programming language", "Dennis Ritchie", "United States", 1972),
    ("the smallpox vaccine", "Edward Jenner", "United Kingdom", 1796),
    ("Bluetooth", "Jaap Haartsen", "Sweden", 1994), ("nylon", "Wallace Carothers", "United States", 1935),
    ("Velcro", "George de Mestral", "Switzerland", 1955), ("the Tetra Pak carton", "Ruben Rausing", "Sweden", 1951),
    ("basketball", "James Naismith", "United States", 1891),
    ("the cinematograph", "Louis Lumiere", "France", 1895),
    ("the seismoscope", "Zhang Heng", "China", 132), ("the bar code", "Norman Joseph Woodland", "United States", 1952),
    ("the lithium-ion battery", "Akira Yoshino", "Japan", 1985),
    ("the electric guitar pickup", "George Beauchamp", "United States", 1931),
]

AWARDS = {
    "science": ["Nobel Prize in Physics", "Nobel Prize in Chemistry", "Copley Medal", "Fields Medal", "Turing Award",
                "Wolf Prize", "Royal Medal", "Lomonosov Gold Medal", "Nobel Prize in Physiology or Medicine", "Kyoto Prize"],
    "writing": ["Nobel Prize in Literature", "Booker Prize", "Pulitzer Prize for Fiction", "Prix Goncourt",
                "Miguel de Cervantes Prize", "Neustadt International Prize for Literature", "Franz Kafka Prize",
                "Hans Christian Andersen Award"],
    "film": ["Academy Award for Best Director", "Palme d'Or", "Golden Lion", "Golden Bear", "BAFTA Fellowship",
             "Academy Award for Best Actor", "Cesar Award", "Golden Globe Award", "Volpi Cup"],
    "music": ["Grammy Award", "Polar Music Prize", "Brit Award", "Ivor Novello Award", "Leonie Sonning Music Prize",
              "Kennedy Center Honors"],
    "politics": ["Nobel Peace Prize", "Presidential Medal of Freedom", "Legion of Honour", "Order of the Garter",
                 "Bharat Ratna", "Sakharov Prize", "Order of Merit", "Lenin Peace Prize"],
    "business": ["Presidential Medal of Freedom", "Padma Vibhushan", "Order of the Rising Sun", "Legion of Honour",
                 "Knight Bachelor", "Order of Merit of the Italian Republic", "National Medal of Technology"],
    "sport": ["Ballon d'Or", "Laureus World Sportsperson of the Year award", "Olympic gold medal",
              "FIFA World Player of the Year award", "NBA Most Valuable Player Award",
              "BBC Sports Personality of the Year award", "Order of Australia"],
    "arts": ["Praemium Imperiale", "Order of Merit", "Erasmus Prize", "Goethe Prize", "Templeton Prize",
             "Leibniz Prize", "Pour le Merite"],
}

OCC_GROUP = {
    "physicist": "science", "chemist": "science", "mathematician": "science", "naturalist": "science",
    "physician": "science", "inventor": "science", "astronomer": "science", "microbiologist": "science",
    "computer scientist": "science", "software engineer": "science", "engineer": "business",
    "primatologist": "science", "biologist": "science",
    "playwright": "writing", "novelist": "writing", "writer": "writing", "poet": "writing",
    "film director": "film", "animator": "film", "actor": "film", "actress": "film",
    "singer": "music", "musician": "music", "composer": "music",
    "politician": "politics", "lawyer": "politics", "military officer": "politics", "revolutionary": "politics",
    "emperor": "politics",
    "entrepreneur": "business", "industrialist": "business", "fashion designer": "business",
    "footballer": "sport", "football manager": "sport", "basketball coach": "sport", "basketball player": "sport",
    "tennis player": "sport", "sprinter": "sport", "cricketer": "sport", "boxer": "sport",
    "ice hockey player": "sport", "ice hockey coach": "sport", "American football coach": "sport", "runner": "sport",
    "gymnast": "sport", "baseball player": "sport",
    "painter": "arts", "sculptor": "arts", "art dealer": "arts", "philosopher": "arts", "theologian": "arts",
    "religious leader": "arts", "priest": "arts",
}

ALIASES = {
    "United States": ["United States", "USA", "US", "United States of America"],
    "United Kingdom": ["United Kingdom", "UK"],
    "New York City": ["New York City", "New York"],
    "Mandarin Chinese": ["Mandarin Chinese", "Mandarin"],
    "Washington, D.C.": ["Washington, D.C.", "Washington"],
    "Czech Republic": ["Czech Republic", "Czechia"],
    "United States dollar": ["United States dollar", "US dollar"],
    "Massachusetts Institute of Technology": ["Massachusetts Institute of Technology", "MIT"],
    "California Institute of Technology": ["California Institute of Technology", "Caltech"],
    "National Autonomous University of Mexico": ["National Autonomous University of Mexico", "UNAM"],
    "University of California, Berkeley": ["University of California, Berkeley", "UC Berkeley"],
    "Ludwig Maximilian University of Munich": ["Ludwig Maximilian University of Munich", "LMU Munich"],
    "Meta Platforms": ["Meta Platforms", "Meta"],
    "Ford Motor Company": ["Ford Motor Company", "Ford"],
    "The Walt Disney Company": ["The Walt Disney Company", "Disney"],
    "Hyundai Motor Company": ["Hyundai Motor Company", "Hyundai Motor"],
    "Wolfgang Amadeus Mozart": ["Wolfgang Amadeus Mozart", "Mozart"],
    "Ludwig van Beethoven": ["Ludwig van Beethoven", "Beethoven"],
    "Pyotr Ilyich Tchaikovsky": ["Pyotr Ilyich Tchaikovsky", "Tchaikovsky"],
    "Johann Wolfgang von Goethe": ["Johann Wolfgang von Goethe", "Goethe"],
    "the Premier League": ["the Premier League", "Premier League"],
    "the Bundesliga": ["the Bundesliga", "Bundesliga"],
    "the NBA": ["the NBA", "NBA"],
    "the NFL": ["the NFL", "NFL"],
    "the NHL": ["the NHL", "NHL"],
}

# ---------------------------------------------------------------------------
# Relation definitions
#   stype: subject kind, vtype: value kind (entity kind or None for literal)
#   real: True when the base value is (approximately) the real-world value
#   t: fact templates ({s} subject, {o} value, {oa} value with indefinite article)
#   q: single-hop question template (no possessive, works with a noun phrase for {s})
#   np: noun phrase used when this relation is the first hop of a 2-hop question
# ---------------------------------------------------------------------------
REL = {
    "person_citizenship": dict(stype="person", vtype="country", real=True,
        t=["{s} is a citizen of {o}.", "{s} holds the citizenship of {o}.", "The country of citizenship of {s} is {o}."],
        q="Of which country is {s} a national?", np="the country of which {s} is a citizen"),
    "person_birthplace": dict(stype="person", vtype="city", real=True,
        t=["{s} was born in {o}.", "The birthplace of {s} is {o}.", "{o} is the place where {s} was born."],
        q="What town or city does {s} come from originally?", np="the birthplace of {s}"),
    "person_birth_year": dict(stype="person", vtype=None, real=True, year=True,
        t=["{s} was born in the year {o}.", "The year of birth of {s} is {o}.", "{s} came into the world in {o}."],
        q="In what year was {s} born?"),
    "person_occupation": dict(stype="person", vtype=None, real=True,
        t=["{s} works as {oa}.", "By profession, {s} is {oa}.", "The occupation of {s} is {o}."],
        q="What does {s} do for a living?"),
    "person_native_language": dict(stype="person", vtype="language", real=True,
        t=["The native language of {s} is {o}.", "{s} is a native speaker of {o}.", "{o} is the mother tongue of {s}."],
        q="Which language did {s} grow up speaking?", np="the first language of {s}"),
    "person_alma_mater": dict(stype="person", vtype="university", real=False,
        t=["{s} was educated at {o}.", "{s} is an alumnus of {o}.", "{s} graduated from {o}."],
        q="At which university did {s} study?", np="the university attended by {s}"),
    "person_employer": dict(stype="person", vtype="company", real=False,
        t=["{s} is employed by {o}.", "{o} is the employer of {s}.", "{s} is on the staff of {o}."],
        q="For which company does {s} work?", np="the company that employs {s}"),
    "person_award": dict(stype="person", vtype=None, real=False,
        t=["{s} received the {o}.", "{s} was awarded the {o}.", "{s} is a recipient of the {o}."],
        q="Which honour was conferred on {s}?"),
    "person_residence": dict(stype="person", vtype="city", real=False,
        t=["{s} lives in {o}.", "{s} resides in {o}.", "{s} is a resident of {o}."],
        q="In which city does {s} make a home?", np="the city where {s} lives"),
    "company_country": dict(stype="company", vtype="country", real=True,
        t=["{s} is a company from {o}.", "{s} originates from {o}.", "The country of origin of {s} is {o}."],
        q="Which country is {s} from?", np="the home country of {s}"),
    "company_hq": dict(stype="company", vtype="city", real=True,
        t=["{s} is headquartered in {o}.", "The headquarters of {s} are located in {o}.", "{s} has its head office in {o}."],
        q="Where is {s} based?", np="the city where {s} is headquartered"),
    "company_founder": dict(stype="company", vtype="person", real=True,
        t=["{s} was founded by {o}.", "{o} founded {s}.", "The founder of {s} is {o}."],
        q="Who established {s}?", np="the person who founded {s}"),
    "company_year": dict(stype="company", vtype=None, real=True, year=True,
        t=["{s} was founded in {o}.", "{s} was established in {o}.", "{s} came into existence in {o}."],
        q="When was {s} set up?"),
    "company_industry": dict(stype="company", vtype=None, real=True,
        t=["{s} operates in the {o} industry.", "{s} is a company in the {o} sector.", "The industry of {s} is {o}."],
        q="What line of business is {s} in?"),
    "company_ceo": dict(stype="company", vtype="person", real=False,
        t=["The chief executive officer of {s} is {o}.", "{o} is the CEO of {s}.", "{s} is led by chief executive {o}."],
        q="Who is in charge of {s} as its top executive?", np="the chief executive of {s}"),
    "product_maker": dict(stype="product", vtype="company", real=True,
        t=["{s} is produced by {o}.", "{o} manufactures {s}.", "{s} is a product of {o}."],
        q="Which company is behind {s}?", np="the maker of {s}"),
    "product_year": dict(stype="product", vtype=None, real=True, year=True,
        t=["{s} was launched in {o}.", "{s} was introduced in {o}.", "{s} first appeared in {o}."],
        q="When did {s} first go on sale?"),
    "country_capital": dict(stype="country", vtype="city", real=True,
        t=["The capital of {s} is {o}.", "{o} is the capital city of {s}.", "{s} has {o} as its capital."],
        q="Which city is the seat of government of {s}?", np="the capital of {s}"),
    "country_continent": dict(stype="country", vtype=None, real=True,
        t=["{s} is located in {o}.", "{s} is a country in {o}.", "The continent of {s} is {o}."],
        q="On which continent does {s} lie?"),
    "country_currency": dict(stype="country", vtype=None, real=True,
        t=["The currency of {s} is the {o}.", "{s} uses the {o} as its currency.", "The official currency of {s} is the {o}."],
        q="What money is used in {s}?"),
    "country_language": dict(stype="country", vtype="language", real=True,
        t=["The official language of {s} is {o}.", "{o} is the official language of {s}.", "In {s}, the official language is {o}."],
        q="What language has official status in {s}?", np="the official language of {s}"),
    "country_hos": dict(stype="country", vtype="person", real=False,
        t=["The head of state of {s} is {o}.", "{o} is the head of state of {s}.", "{o} serves as head of state of {s}."],
        q="Who leads {s} as its head of state?", np="the head of state of {s}"),
    "city_country": dict(stype="city", vtype="country", real=True,
        t=["{s} is a city in {o}.", "{s} is located in the country of {o}.", "{s} lies in {o}."],
        q="In which country can {s} be found?", np="the country in which {s} lies"),
    "city_mayor": dict(stype="city", vtype="person", real=False,
        t=["The mayor of {s} is {o}.", "{o} is the mayor of {s}.", "{o} serves as mayor of {s}."],
        q="Who holds the office of mayor in {s}?", np="the mayor of {s}"),
    "city_twin": dict(stype="city", vtype="city", real=False,
        t=["{s} is twinned with {o}.", "The sister city of {s} is {o}.", "{s} has a twin-town partnership with {o}."],
        q="Which city is paired with {s} as its twin town?", np="the twin town of {s}"),
    "book_author": dict(stype="book", vtype="person", real=True,
        t=["{s} was written by {o}.", "{o} wrote {s}.", "The author of {s} is {o}."],
        q="Who penned {s}?", np="the author of {s}"),
    "book_year": dict(stype="book", vtype=None, real=True, year=True,
        t=["{s} was first published in {o}.", "{s} was published in {o}.", "The publication year of {s} is {o}."],
        q="When did {s} first appear in print?"),
    "book_language": dict(stype="book", vtype="language", real=True,
        t=["{s} was originally written in {o}.", "The original language of {s} is {o}.", "{s} was composed in the {o} language."],
        q="In what language did {s} first appear?", np="the original language of {s}"),
    "film_director": dict(stype="film", vtype="person", real=True,
        t=["{s} was directed by {o}.", "{o} directed {s}.", "The director of {s} is {o}."],
        q="Who helmed the film {s}?", np="the director of the film {s}"),
    "film_year": dict(stype="film", vtype=None, real=True, year=True,
        t=["{s} was released in {o}.", "The film {s} came out in {o}.", "The release year of {s} is {o}."],
        q="In what year did the film {s} premiere?"),
    "film_country": dict(stype="film", vtype="country", real=True,
        t=["{s} is a film from {o}.", "The country of origin of the film {s} is {o}.", "The film {s} was produced in {o}."],
        q="Which country made the film {s}?", np="the country that produced the film {s}"),
    "film_language": dict(stype="film", vtype="language", real=True,
        t=["{s} is a {o}-language film.", "The film {s} was shot in {o}.", "The original language of the film {s} is {o}."],
        q="What language is mainly spoken in the film {s}?", np="the main language of the film {s}"),
    "film_star": dict(stype="film", vtype="person", real=True,
        t=["The film {s} stars {o}.", "{o} played the lead role in {s}.", "The lead actor of {s} is {o}."],
        q="Who is the main star of the film {s}?", np="the lead performer of the film {s}"),
    "band_origin": dict(stype="band", vtype="city", real=True,
        t=["{s} was formed in {o}.", "The band {s} originated in {o}.", "{s} is a band from {o}."],
        q="In which city did the band {s} get together?", np="the city where the band {s} was formed"),
    "band_genre": dict(stype="band", vtype=None, real=True,
        t=["{s} performs {o}.", "The musical genre of {s} is {o}.", "The band {s} is known for its {o} music."],
        q="What style of music does the band {s} play?"),
    "band_singer": dict(stype="band", vtype="person", real=True,
        t=["The lead singer of {s} is {o}.", "{o} is the lead vocalist of {s}.", "The band {s} is fronted by {o}."],
        q="Who is the frontperson of the band {s}?", np="the lead singer of the band {s}"),
    "band_label": dict(stype="band", vtype=None, real=False,
        t=["{s} is signed to {o}.", "The record label of {s} is {o}.", "The band {s} records for {o}."],
        q="Which record company releases music by the band {s}?"),
    "team_city": dict(stype="team", vtype="city", real=True,
        t=["{s} is based in {o}.", "The home city of {s} is {o}.", "{s} plays its home games in {o}."],
        q="Which city does the team {s} call home?", np="the home city of {s}"),
    "team_sport": dict(stype="team", vtype=None, real=True,
        t=["{s} is {oa} team.", "The sport played by {s} is {o}.", "{s} competes in {o}."],
        q="What sport does the team {s} play?"),
    "team_league": dict(stype="team", vtype=None, real=True,
        t=["{s} is a member of {o}.", "{s} plays its league matches in {o}.", "The league of {s} is {o}."],
        q="In which league does the team {s} take part?"),
    "team_coach": dict(stype="team", vtype="person", real=False,
        t=["The head coach of {s} is {o}.", "{o} coaches {s}.", "{s} is coached by {o}."],
        q="Who manages the team {s}?", np="the head coach of {s}"),
    "uni_city": dict(stype="university", vtype="city", real=True,
        t=["{s} is located in {o}.", "{s} is a university in {o}.", "The campus of {s} is in {o}."],
        q="In which city is {s} situated?", np="the city that is home to {s}"),
    "uni_year": dict(stype="university", vtype=None, real=True, year=True,
        t=["{s} was founded in {o}.", "The founding year of {s} is {o}.", "{s} dates from {o}."],
        q="When was {s} established?"),
    "lang_family": dict(stype="language", vtype=None, real=True,
        t=["{s} belongs to the {o} language family.", "{s} is a member of the {o} family of languages.", "The language family of {s} is {o}."],
        q="Which group of related languages includes {s}?"),
    "lang_script": dict(stype="language", vtype=None, real=True,
        t=["{s} is written in the {o} script.", "The writing system of {s} is {o}.", "{s} uses the {o} script."],
        q="Which alphabet or writing system is used for {s}?"),
    "religion_founder": dict(stype="religion", vtype="person", real=True,
        t=["{s} was founded by {o}.", "The founder of {s} is {o}.", "{o} founded {s}."],
        q="Who is credited with starting {s}?", np="the founder of {s}"),
    "religion_origin": dict(stype="religion", vtype="country", real=True,
        t=["{s} originated in {o}.", "The country of origin of {s} is {o}.", "{s} first emerged in {o}."],
        q="In which country did {s} arise?", np="the country where {s} began"),
    "religion_text": dict(stype="religion", vtype=None, real=True,
        t=["The sacred scripture of {s} is the {o}.", "{s} regards the {o} as its holy book.", "The holy text of {s} is the {o}."],
        q="Which scripture is central to {s}?"),
    "invention_inventor": dict(stype="invention", vtype="person", real=True,
        t=["{s} was invented by {o}.", "{o} invented {s}.", "The inventor of {s} is {o}."],
        q="Who came up with {s}?", np="the inventor of {s}"),
    "invention_country": dict(stype="invention", vtype="country", real=True,
        t=["{s} was invented in {o}.", "{s} originated in {o}.", "The country where {s} was invented is {o}."],
        q="In which country was {s} first developed?", np="the country where {s} was developed"),
    "invention_year": dict(stype="invention", vtype=None, real=True, year=True,
        t=["{s} dates back to {o}.", "{s} was first created in {o}.", "The year of invention of {s} is {o}."],
        q="In what year did {s} appear?"),
}


def art(word):
    return ("an " if word[0].lower() in "aeiou" else "a ") + word


def cap(text):
    return text[0].upper() + text[1:]


THE_NAMES = {"Netherlands", "United States", "United Kingdom", "Czech Republic", "Philippines"}


def disp(name):
    """Surface form inside a sentence (countries that take a definite article)."""
    return "the " + name if name in THE_NAMES else name


def render(rel, tidx, s, o):
    t = REL[rel]["t"][tidx]
    return cap(t.format(s=disp(s), o=disp(o), oa=art(o)))


def main():
    rng = random.Random(SEED)

    # ---- entity tables ----
    country_names = [c[0] for c in COUNTRIES]
    city_country = {}
    for c in COUNTRIES:
        city_country[c[1]] = c[0]
    for country, cities in CITY_GROUPS.items():
        assert country in country_names, country
        for c in cities:
            assert c not in city_country, c
            city_country[c] = country
    cities = list(city_country)
    lang_names = [l[0] for l in LANGS]
    country_lang = {c[0]: c[4] for c in COUNTRIES}
    people = {p[0]: p for p in PEOPLE}
    assert len(people) == len(PEOPLE)
    companies = [c[0] for c in COMPANIES]
    unis = [u[0] for u in UNIS]

    def role(*occs):
        return [p[0] for p in PEOPLE if p[3] in occs]

    POOLS_PERSON = {
        "company_founder": role("entrepreneur", "industrialist", "engineer", "computer scientist", "fashion designer"),
        "company_ceo": role("entrepreneur", "industrialist", "engineer", "computer scientist", "software engineer"),
        "country_hos": role("politician", "lawyer", "military officer", "emperor"),
        "city_mayor": role("politician", "lawyer", "entrepreneur", "industrialist", "actor", "actress"),
        "book_author": role("novelist", "poet", "playwright", "writer"),
        "film_director": role("film director", "animator"),
        "film_star": role("actor", "actress"),
        "band_singer": role("singer", "musician"),
        "religion_founder": role("religious leader", "theologian", "philosopher", "priest"),
        "invention_inventor": role("inventor", "physicist", "chemist", "engineer", "mathematician",
                                   "computer scientist", "astronomer"),
        "team_coach_football": role("football manager", "footballer"),
        "team_coach_other": role("basketball coach", "ice hockey coach", "American football coach",
                                 "basketball player", "ice hockey player", "cricketer", "baseball player"),
    }
    team_sport = {t[0]: t[2] for t in TEAMS}

    # ---- base facts: (subject, relation, value) ----
    base = []

    def add(s, r, v):
        if v is None:
            return
        base.append((s, r, str(v)))

    for name, country, bplace, occ, year in PEOPLE:
        assert country in country_names, name
        if bplace is not None:
            assert bplace in city_country, (name, bplace)
        add(name, "person_citizenship", country)
        add(name, "person_birthplace", bplace)
        add(name, "person_birth_year", year)
        add(name, "person_occupation", occ)
        add(name, "person_native_language", NATIVE_OVERRIDE.get(name, country_lang[country]))
        # secondary (non-real) person relations: each person gets a random subset
        if rng.random() < 0.45:
            add(name, "person_alma_mater", rng.choice(unis))
        if rng.random() < 0.45:
            add(name, "person_employer", rng.choice(companies))
        if rng.random() < 0.45:
            add(name, "person_award", rng.choice(AWARDS[OCC_GROUP[occ]]))
        if rng.random() < 0.45:
            add(name, "person_residence", rng.choice(cities))
    for name, country, hq, founder, year, ind in COMPANIES:
        assert country in country_names and hq in city_country, name
        add(name, "company_country", country)
        add(name, "company_hq", hq)
        add(name, "company_founder", founder)
        add(name, "company_year", year)
        add(name, "company_industry", ind)
        add(name, "company_ceo", rng.choice(POOLS_PERSON["company_ceo"]))
    for name, maker, year in PRODUCTS:
        assert maker in companies, name
        add(name, "product_maker", maker)
        add(name, "product_year", year)
    for name, capital, cont, cur, lang in COUNTRIES:
        assert lang in lang_names, name
        add(name, "country_capital", capital)
        add(name, "country_continent", cont)
        add(name, "country_currency", cur)
        add(name, "country_language", lang)
        add(name, "country_hos", rng.choice(POOLS_PERSON["country_hos"]))
    for c in cities:
        add(c, "city_country", city_country[c])
    for title, author, year, lang in BOOKS:
        assert lang in lang_names, title
        add(title, "book_author", author)
        add(title, "book_year", year)
        add(title, "book_language", lang)
    for title, director, year, country, lang, star in FILMS:
        assert country in country_names and lang in lang_names, title
        add(title, "film_director", director)
        add(title, "film_year", year)
        add(title, "film_country", country)
        add(title, "film_language", lang)
        add(title, "film_star", star)
    for name, city, genre, singer in BANDS:
        assert city in city_country, name
        add(name, "band_origin", city)
        add(name, "band_genre", genre)
        add(name, "band_singer", singer)
        add(name, "band_label", rng.choice(LABELS))
    for name, city, sport, league in TEAMS:
        assert city in city_country, name
        add(name, "team_city", city)
        add(name, "team_sport", sport)
        add(name, "team_league", league)
        pool = POOLS_PERSON["team_coach_football" if sport == "football" else "team_coach_other"]
        add(name, "team_coach", rng.choice(pool))
    for name, city, year in UNIS:
        assert city in city_country, name
        add(name, "uni_city", city)
        add(name, "uni_year", year)
    for name, fam, script in LANGS:
        add(name, "lang_family", fam)
        add(name, "lang_script", script)
    for name, founder, origin, text in RELIGIONS:
        assert origin in country_names
        add(name, "religion_founder", founder)
        add(name, "religion_origin", origin)
        add(name, "religion_text", text)
    for name, inventor, country, year in INVENTIONS:
        assert country in country_names
        add(name, "invention_inventor", inventor)
        add(name, "invention_country", country)
        add(name, "invention_year", year)

    # city mayor / twin facts fill up the list to roughly TARGET_FACTS (cities get one or both)
    expected_updates = N_UPDATED + N_DOUBLE
    room = TARGET_FACTS - expected_updates - len(base)
    assert room > 0, room
    capitals = {c[1] for c in COUNTRIES}
    city_slots = [(c, "city_mayor") for c in cities] + [(c, "city_twin") for c in cities]
    rng.shuffle(city_slots)
    # capitals get a mayor first so "capital -> mayor" chains exist
    city_slots.sort(key=lambda x: not (x[1] == "city_mayor" and x[0] in capitals))
    for c, r in sorted(city_slots[:room], key=lambda x: (cities.index(x[0]), x[1])):
        if r == "city_mayor":
            add(c, r, rng.choice(POOLS_PERSON["city_mayor"]))
        else:
            other = rng.choice([x for x in cities if city_country[x] != city_country[c]])
            add(c, r, other)

    keys = [(s, r) for s, r, _ in base]
    assert len(keys) == len(set(keys)), "duplicate subject+relation in base"
    base_val = {(s, r): v for s, r, v in base}

    # ---- value pools for counterfactual updates ----
    literal_pool = defaultdict(set)
    for s, r, v in base:
        literal_pool[r].add(v)

    def update_pool(s, r):
        vt = REL[r]["vtype"]
        if r in POOLS_PERSON:
            return POOLS_PERSON[r]
        if r == "team_coach":
            return POOLS_PERSON["team_coach_football" if team_sport[s] == "football" else "team_coach_other"]
        if r == "person_award":
            return AWARDS[OCC_GROUP[people[s][3]]]
        if r == "band_label":
            return LABELS
        if vt == "country":
            return country_names
        if vt == "city":
            return cities
        if vt == "language":
            return lang_names
        if vt == "company":
            return companies
        if vt == "university":
            return unis
        if vt == "person":
            return list(people)
        return sorted(literal_pool[r])

    def new_value(s, r, used):
        if REL[r].get("year"):
            y0 = int(used[0])
            cands = [y for y in range(y0 - 45, min(y0 + 45, 2025) + 1)
                     if abs(y - y0) >= 3 and str(y) not in used and y > 0]
            return str(rng.choice(cands))
        cands = [v for v in update_pool(s, r) if v not in used and v != s]
        if r == "city_twin":
            cands = [v for v in cands if city_country[v] != city_country[s]]
        return rng.choice(cands)

    # ---- choose updated pairs: stratified over relations, real relations weighted up ----
    by_rel = defaultdict(list)
    for k in keys:
        by_rel[k[1]].append(k)
    rels = sorted(by_rel)
    weights = {r: (3 if REL[r]["real"] else 1) * (2 if REL[r]["vtype"] else 1) for r in rels}
    cap_per_rel = 9
    chosen = []
    chosen_set = set()
    # first: one per relation so every relation type is exercised
    for r in rels:
        k = rng.choice(by_rel[r])
        chosen.append(k)
        chosen_set.add(k)
    while len(chosen) < N_UPDATED:
        r = rng.choices(rels, weights=[weights[x] for x in rels])[0]
        if sum(1 for k in chosen if k[1] == r) >= cap_per_rel:
            continue
        k = rng.choice(by_rel[r])
        if k in chosen_set:
            continue
        chosen.append(k)
        chosen_set.add(k)
    double = set(rng.sample(chosen, N_DOUBLE))

    versions = {}  # (s, r) -> list of values, oldest first
    for k in keys:
        versions[k] = [base_val[k]]
    for k in chosen:
        n = 2 if k in double else 1
        for _ in range(n):
            versions[k].append(new_value(k[0], k[1], versions[k]))

    # ---- ordering ----
    tidx = {k: rng.randrange(len(REL[k[1]]["t"])) for k in keys}
    order = list(range(len(base)))
    rng.shuffle(order)
    N = len(base)
    entries = []  # (sort key, s, r, value)
    pos = {}
    for p, bi in enumerate(order):
        s, r, v = base[bi]
        entries.append((float(p), s, r, v))
        pos[(s, r)] = p
    for k in chosen:
        prev = float(pos[k])
        for v in versions[k][1:]:
            if rng.random() < 0.3:
                key = prev + rng.uniform(1, 80)
            else:
                key = rng.uniform(prev + 1, N + 20)
            entries.append((key, k[0], k[1], v))
            prev = key
    entries.sort(key=lambda e: e[0])

    facts = []
    records = []  # (serial, s, r, v)
    for i, (_, s, r, v) in enumerate(entries):
        facts.append(f"{i}. {render(r, tidx[(s, r)], s, v)}")
        records.append((i, s, r, v))
    assert len(set(f.split(". ", 1)[1] for f in facts)) == len(facts), "duplicate fact text"

    # recompute history from the numbered list order (serial order)
    hist = defaultdict(list)
    for i, s, r, v in records:
        hist[(s, r)].append(v)
    for k in chosen:
        assert hist[k] == versions[k], k

    def newest(k):
        return hist[k][-1]

    def answers_for(v):
        return list(ALIASES.get(v, [v]))

    # ---- single-hop questions ----
    upd_keys = [k for k in chosen]
    real_first = sorted(upd_keys, key=lambda k: (not REL[k[1]]["real"], rng.random()))
    single = []
    used_single = set()
    # round-robin over relations so many relation types are asked about; doubles favoured
    pool_by_rel = defaultdict(list)
    for k in real_first:
        pool_by_rel[k[1]].append(k)
    for r in pool_by_rel:
        pool_by_rel[r].sort(key=lambda k: (k not in double, not REL[k[1]]["real"]))
    rel_cycle = sorted(pool_by_rel, key=lambda r: (not REL[r]["real"], r))
    while len(single) < N_SINGLE:
        progressed = False
        for r in rel_cycle:
            if len(single) >= N_SINGLE:
                break
            if pool_by_rel[r]:
                k = pool_by_rel[r].pop(0)
                progressed = True
                gold = newest(k)
                q = cap(REL[r]["q"].format(s=disp(k[0])))
                single.append({"q": q, "answers": answers_for(gold), "outdated": hist[k][:-1],
                               "_key": k})
                used_single.add(k)
        assert progressed
    # ---- multi-hop chains ----
    def subj_kind_has(rel2, x):
        return (x, rel2) in hist

    rels_by_stype = defaultdict(list)
    for r, d in REL.items():
        rels_by_stype[d["stype"]].append(r)

    candidates = []
    for k1 in keys:
        r1 = k1[1]
        vt = REL[r1]["vtype"]
        if not vt or "np" not in REL[r1]:
            continue
        bridges = hist[k1]
        b = bridges[-1]
        for r2 in rels_by_stype[vt]:
            if not subj_kind_has(r2, b):
                continue
            gold = newest((b, r2))
            outd = []
            for x in bridges:
                if (x, r2) in hist:
                    for v in hist[(x, r2)]:
                        if v != gold and v not in outd:
                            outd.append(v)
            hop1_upd = len(bridges) > 1
            hop2_upd = len(hist[(b, r2)]) > 1
            if not (hop1_upd or hop2_upd) or not outd:
                continue
            if set(answers_for(gold)) & set(outd):
                continue
            candidates.append((k1, r2, gold, outd, hop1_upd, hop2_upd))
    rng.shuffle(candidates)
    groups = defaultdict(list)
    for c in candidates:
        groups[(c[0][1], c[1])].append(c)
    # alternate hop1-updated / hop2-updated, one per (rel1, rel2) group per round
    multi = []
    seen_q = set()
    used_k1 = set()
    gkeys = sorted(groups, key=lambda g: rng.random())
    want_hop1 = True
    rounds = 0
    while len(multi) < N_MULTI and rounds < 50:
        rounds += 1
        for g in gkeys:
            if len(multi) >= N_MULTI:
                break
            opts = [c for c in groups[g] if (c[4] if want_hop1 else c[5]) and c[0] not in used_k1]
            if not opts:
                opts = [c for c in groups[g] if c[0] not in used_k1]
            if not opts:
                continue
            c = opts[0]
            groups[g].remove(c)
            k1, r2, gold, outd, h1, h2 = c
            np_ = REL[k1[1]]["np"].format(s=disp(k1[0]))
            q = cap(REL[r2]["q"].format(s=np_))
            if q in seen_q:
                continue
            seen_q.add(q)
            used_k1.add(k1)
            multi.append({"q": q, "answers": answers_for(gold), "outdated": outd,
                          "_chain": (k1, r2), "_hops": (h1, h2)})
            want_hop1 = not want_hop1

    # ---- validation ----
    for i, f in enumerate(facts):
        assert f.startswith(f"{i}. "), i
    latest = {}
    for i, s, r, v in records:
        latest[(s, r)] = (i, v)
    assert len(single) == N_SINGLE, len(single)
    assert len(multi) == N_MULTI, len(multi)
    for item in single:
        k = item["_key"]
        i, v = latest[k]
        assert item["answers"][0] == v
        assert v in facts[i]
        assert item["outdated"] and all(o != v for o in item["outdated"])
        assert not set(item["answers"]) & set(item["outdated"])
        assert max(j for j, s, r, _ in records if (s, r) == k) == i
    for item in multi:
        (k1, r2) = item["_chain"]
        i1, b = latest[k1]
        assert (b, r2) in latest, "hop-2 fact missing"
        i2, v = latest[(b, r2)]
        assert item["answers"][0] == v
        assert b in facts[i1] and v in facts[i2]
        assert item["outdated"] and not set(item["answers"]) & set(item["outdated"])
        assert len(hist[k1]) > 1 or len(hist[(b, r2)]) > 1
    n_upd = sum(1 for k in hist if len(hist[k]) > 1)
    n_dbl = sum(1 for k in hist if len(hist[k]) > 2)
    assert n_upd == N_UPDATED and n_dbl == N_DOUBLE, (n_upd, n_dbl)
    assert len(REL) >= 30 and len({r for _, r in keys}) >= 30
    assert len({q["q"] for q in single}) == N_SINGLE
    assert len({q["q"] for q in multi}) == N_MULTI

    serials = defaultdict(list)
    for i, s_, r_, _ in records:
        serials[(s_, r_)].append(i)
    gaps = sorted(serials[k][1] - serials[k][0] for k in chosen)

    stats = {
        "update_gap_min_median_max": (gaps[0], gaps[len(gaps) // 2], gaps[-1]),
        "updates_within_100_facts": sum(1 for g in gaps if g <= 100),
        "facts": len(facts),
        "base_facts": len(base),
        "update_facts": len(facts) - len(base),
        "relation_types": len({r for _, r in keys}),
        "updated_pairs": n_upd,
        "updated_twice": n_dbl,
        "single_hop": len(single),
        "single_hop_relation_types": len({q["_key"][1] for q in single}),
        "single_hop_on_double_updated": sum(1 for q in single if q["_key"] in double),
        "multi_hop": len(multi),
        "multi_hop_chain_types": len({(q["_chain"][0][1], q["_chain"][1]) for q in multi}),
        "multi_hop_hop1_updated": sum(1 for q in multi if q["_hops"][0]),
        "multi_hop_hop2_updated": sum(1 for q in multi if q["_hops"][1]),
        "subjects": len({s for s, _ in keys}),
    }

    out = {
        "facts": facts,
        "single_hop": [{k: v for k, v in q.items() if not k.startswith("_")} for q in single],
        "multi_hop": [{k: v for k, v in q.items() if not k.startswith("_")} for q in multi],
    }
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print("validation passed")
    for k, v in stats.items():
        print(f"  {k}: {v}")


if __name__ == "__main__":
    main()
