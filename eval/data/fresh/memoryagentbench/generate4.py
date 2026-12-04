#!/usr/bin/env python3
"""Fresh "facts that change" set 4 (multi-hop heavy), FactConsolidation-style.

Standard library only, fixed seed. Writes set4.json next to this file.
Rule of the task: when two facts share subject + relation, the one with the
larger serial number is the current one.
"""
import json
import os
import random

SEED = 20261204
rng = random.Random(SEED)
HERE = os.path.dirname(os.path.abspath(__file__))

# --------------------------------------------------------------------------
# Hand-written entity lists
# --------------------------------------------------------------------------
PEOPLE = """Albert Einstein|Marie Curie|Isaac Newton|Charles Darwin|Nikola Tesla|Ada Lovelace|Alan Turing|Rosalind Franklin|Niels Bohr|Max Planck|Werner Heisenberg|Erwin Schrodinger|Enrico Fermi|Richard Feynman|Paul Dirac|Lise Meitner|Dmitri Mendeleev|Louis Pasteur|Gregor Mendel|Galileo Galilei|Johannes Kepler|Nicolaus Copernicus|Michael Faraday|James Clerk Maxwell|Stephen Hawking|Carl Sagan|Jane Goodall|Barbara McClintock|Linus Pauling|Srinivasa Ramanujan|Emmy Noether|John von Neumann|Kurt Godel|Grace Hopper|Tim Berners-Lee|Claude Shannon|Edwin Hubble|Chien-Shiung Wu|Dorothy Hodgkin|Rachel Carson|William Shakespeare|Jane Austen|Charles Dickens|Leo Tolstoy|Fyodor Dostoevsky|Mark Twain|Ernest Hemingway|Virginia Woolf|James Joyce|Franz Kafka|Gabriel Garcia Marquez|Toni Morrison|George Orwell|Herman Melville|Haruki Murakami|Chinua Achebe|Jorge Luis Borges|Margaret Atwood|Kazuo Ishiguro|Salman Rushdie|Orhan Pamuk|Victor Hugo|Albert Camus|Simone de Beauvoir|Umberto Eco|Italo Calvino|Mary Shelley|Emily Bronte|Charlotte Bronte|Oscar Wilde|J. R. R. Tolkien|C. S. Lewis|Agatha Christie|Arthur Conan Doyle|John Steinbeck|F. Scott Fitzgerald|William Faulkner|Harper Lee|Zadie Smith|Chimamanda Ngozi Adichie|Isabel Allende|Pablo Neruda|Rabindranath Tagore|Naguib Mahfouz|Yukio Mishima|Milan Kundera|Vladimir Nabokov|Doris Lessing|Alice Munro|Cormac McCarthy|Thomas Mann|Hermann Hesse|Gunter Grass|Marcel Proust|Alexandre Dumas|Jules Verne|H. G. Wells|Aldous Huxley|Ray Bradbury|Isaac Asimov|Ursula K. Le Guin|Philip K. Dick|Kurt Vonnegut|Sylvia Plath|Paulo Coelho|Elena Ferrante|Hilary Mantel|Ian McEwan|Arundhati Roy|Vikram Seth|Mo Yan|Han Kang|Steven Spielberg|Stanley Kubrick|Alfred Hitchcock|Akira Kurosawa|Martin Scorsese|Francis Ford Coppola|Quentin Tarantino|Christopher Nolan|Greta Gerwig|Sofia Coppola|Federico Fellini|Ingmar Bergman|Pedro Almodovar|Bong Joon-ho|Hayao Miyazaki|Agnes Varda|Jean-Luc Godard|Francois Truffaut|Wong Kar-wai|Satyajit Ray|Kathryn Bigelow|Ridley Scott|Tony Scott|James Cameron|Peter Jackson|Guillermo del Toro|Alfonso Cuaron|Denis Villeneuve|Wes Anderson|Paul Thomas Anderson|Jane Campion|Spike Lee|Ang Lee|Clint Eastwood|Sergio Leone|David Lynch|David Fincher|John Williams|Hans Zimmer|Ennio Morricone|Howard Shore|Danny Elfman|Bernard Herrmann|Joe Hisaishi|Ryuichi Sakamoto|Max Richter|Philip Glass|Jonny Greenwood|Trent Reznor|Freddie Mercury|John Lennon|Paul McCartney|Paul Simon|Paul Simonon|George Harrison|George Michael|Mick Jagger|David Bowie|Bob Dylan|Thom Yorke|Kurt Cobain|Chris Martin|Robert Plant|Jim Morrison|Debbie Harry|Stevie Nicks|Bjork|Adele|Beyonce|Taylor Swift|Kendrick Lamar|Billie Eilish|Dua Lipa|Ed Sheeran|Rihanna|Shakira|Michael Jackson|Janet Jackson|Michael Johnson|Madonna|Amy Winehouse|Florence Welch|Alex Turner|Damon Albarn|Noel Gallagher|Liam Gallagher|Brandon Flowers|Karen O|Win Butler|Lionel Messi|Cristiano Ronaldo|Ronaldinho|Ronaldo Nazario|Zinedine Zidane|Pep Guardiola|Jurgen Klopp|Jose Mourinho|Carlo Ancelotti|Alex Ferguson|Arsene Wenger|Diego Simeone|Mikel Arteta|Xavi Hernandez|Andres Iniesta|Kylian Mbappe|Erling Haaland|Mohamed Salah|Luka Modric|Megan Rapinoe|Serena Williams|Venus Williams|Roger Federer|Rafael Nadal|Novak Djokovic|Usain Bolt|Michael Jordan|Michael B. Jordan|LeBron James|Simone Biles|Tom Hanks|Tom Hardy|Tom Holland|Emma Stone|Emma Watson|Emma Thompson|Meryl Streep|Cate Blanchett|Denzel Washington|Robin Williams|Viola Davis|Natalie Portman|Keanu Reeves|Tilda Swinton|Daniel Day-Lewis|Penelope Cruz|Javier Bardem|Song Kang-ho|Steve Jobs|Steve Wozniak|Bill Gates|Paul Allen|Jeff Bezos|Larry Page|Sergey Brin|Satya Nadella|Sundar Pichai|Tim Cook|Jensen Huang|Lisa Su|Indra Nooyi|Warren Buffett|Masayoshi Son|Akio Morita|Soichiro Honda|Ingvar Kamprad|Coco Chanel|Henry Ford|Walt Disney|Ratan Tata|Mary Barra|Reed Hastings|Zaha Hadid|Frank Gehry|Frank Lloyd Wright|Le Corbusier|Norman Foster|Renzo Piano|I. M. Pei|Tadao Ando|Oscar Niemeyer|Antoni Gaudi|Ludwig Mies van der Rohe|Rem Koolhaas|Bjarke Ingels|Santiago Calatrava|Kengo Kuma|Jony Ive|Dieter Rams|Charles Eames|Ray Eames|Philippe Starck|Marc Newson""".split("|")

CITIES = """London|Paris|Berlin|Madrid|Rome|Lisbon|Vienna|Prague|Warsaw|Budapest|Amsterdam|Brussels|Copenhagen|Stockholm|Oslo|Helsinki|Dublin|Edinburgh|Manchester|Liverpool|Birmingham|Glasgow|Barcelona|Seville|Valencia|Milan|Naples|Turin|Florence|Venice|Munich|Hamburg|Frankfurt|Cologne|Zurich|Geneva|Lyon|Marseille|Bordeaux|Porto|Athens|Istanbul|Ankara|Moscow|Saint Petersburg|Kyiv|Bucharest|Sofia|Belgrade|Zagreb|Krakow|Tallinn|Riga|Vilnius|Reykjavik|New York City|York|Los Angeles|Chicago|San Francisco|Seattle|Boston|Austin|Miami|New Orleans|Detroit|Portland|Portsmouth|Toronto|Montreal|Vancouver|Mexico City|Guadalajara|Havana|Bogota|Lima|Santiago|Santiago de Compostela|San Jose|San Juan|Buenos Aires|Sao Paulo|Rio de Janeiro|Montevideo|Quito|Caracas|Tokyo|Osaka|Kyoto|Seoul|Busan|Beijing|Shanghai|Hong Kong|Taipei|Singapore|Bangkok|Hanoi|Ho Chi Minh City|Manila|Jakarta|Kuala Lumpur|Mumbai|Delhi|Kolkata|Bangalore|Chennai|Karachi|Lahore|Dhaka|Kathmandu|Colombo|Tehran|Baghdad|Dubai|Doha|Riyadh|Tel Aviv|Beirut|Cairo|Alexandria|Casablanca|Marrakesh|Tunis|Lagos|Abuja|Accra|Dakar|Nairobi|Addis Ababa|Kampala|Johannesburg|Cape Town|Durban|Kinshasa|Luanda|Sydney|Melbourne|Brisbane|Perth|Auckland|Wellington|Salzburg|Antwerp|Rotterdam|Gothenburg|Bergen""".split("|")

COUNTRIES = """France|Germany|Spain|Italy|Portugal|United Kingdom|Ireland|Netherlands|Belgium|Switzerland|Austria|Australia|Poland|Czech Republic|Hungary|Slovakia|Slovenia|Greece|Turkey|Sweden|Norway|Denmark|Finland|Iceland|Russia|Ukraine|Romania|Serbia|Croatia|United States|Canada|Mexico|Cuba|Dominica|Dominican Republic|Colombia|Peru|Chile|Argentina|Brazil|Uruguay|Ecuador|Venezuela|Japan|South Korea|North Korea|China|Vietnam|Thailand|Philippines|Indonesia|Malaysia|India|Pakistan|Bangladesh|Nepal|Sri Lanka|Iran|Iraq|Saudi Arabia|Israel|Lebanon|Egypt|Morocco|Tunisia|Nigeria|Niger|Ghana|Guinea|Senegal|Kenya|Ethiopia|Uganda|South Africa|New Zealand""".split("|")

LANGUAGES = """English|French|German|Spanish|Portuguese|Italian|Dutch|Swedish|Norwegian|Danish|Finnish|Icelandic|Polish|Czech|Slovak|Slovene|Hungarian|Greek|Turkish|Russian|Ukrainian|Romanian|Serbian|Croatian|Arabic|Hebrew|Persian|Hindi|Bengali|Urdu|Tamil|Telugu|Japanese|Korean|Mandarin Chinese|Cantonese|Vietnamese|Thai|Indonesian|Malay|Tagalog|Swahili|Amharic|Yoruba|Hausa|Zulu|Georgian|Armenian|Basque|Catalan|Welsh|Irish""".split("|")

COMPANIES = """Apple|Microsoft|Google|Amazon|Meta|Nvidia|Intel|AMD|IBM|Oracle|Samsung|Sony|Panasonic|Nintendo|Toyota|Honda|Nissan|Volkswagen|BMW|Mercedes-Benz|Ferrari|Fiat|Renault|Peugeot|Volvo|Tesla|Ford|General Motors|Boeing|Airbus|Siemens|Philips|Nokia|Ericsson|Spotify|Netflix|Disney|Warner Bros.|Universal Pictures|Paramount Pictures|Columbia Pictures|Studio Ghibli|Pixar|Lionsgate|A24|Penguin Random House|HarperCollins|Simon & Schuster|Macmillan|Hachette|Faber and Faber|Bloomsbury|Gallimard|Suhrkamp|Universal Music Group|Sony Music|Warner Music Group|EMI|Columbia Records|Atlantic Records|Capitol Records|Island Records|XL Recordings|Sub Pop|Rough Trade|Def Jam|Motown|Nike|Adidas|Puma|IKEA|H&M|Zara|Lego|Unilever|Nestle|Coca-Cola|PepsiCo|Heineken|Danone|L'Oreal|Chanel|Louis Vuitton|Gucci|Prada|Rolex|Shell|BP|TotalEnergies|Tata Group|Infosys|Reliance Industries|Alibaba|Tencent|Baidu|Huawei|Xiaomi|Lenovo|ByteDance|Hyundai|LG|Canon|Nikon|Uber|Airbnb|SAP|ARM Holdings|ASML|Qualcomm|Dell|HP|Adobe|Salesforce""".split("|")

UNIVERSITIES = """Harvard University|Stanford University|Massachusetts Institute of Technology|University of Oxford|University of Cambridge|Imperial College London|University College London|London School of Economics|ETH Zurich|Sorbonne University|Heidelberg University|Humboldt University of Berlin|Technical University of Munich|University of Bologna|University of Salamanca|University of Coimbra|KU Leuven|University of Amsterdam|Leiden University|Uppsala University|Lund University|University of Copenhagen|University of Helsinki|University of Oslo|Trinity College Dublin|University of Edinburgh|Charles University|Jagiellonian University|Moscow State University|University of Tokyo|Kyoto University|Seoul National University|Tsinghua University|Peking University|National University of Singapore|University of Hong Kong|Indian Institute of Science|University of Delhi|University of Cape Town|University of Nairobi|Cairo University|University of Sydney|University of Melbourne|University of Toronto|McGill University|University of British Columbia|Yale University|Princeton University|Columbia University|University of Chicago|California Institute of Technology|University of California, Berkeley|University of Michigan|Cornell University|University of Washington|Washington University in St. Louis|University of Buenos Aires|University of Sao Paulo|National Autonomous University of Mexico|University of Chile""".split("|")

BOOKS = """Pride and Prejudice|Moby-Dick|War and Peace|Anna Karenina|Crime and Punishment|The Brothers Karamazov|One Hundred Years of Solitude|Love in the Time of Cholera|Beloved|Song of Solomon|Nineteen Eighty-Four|Animal Farm|Ulysses|Dubliners|Mrs Dalloway|To the Lighthouse|The Trial|The Castle|The Metamorphosis|The Great Gatsby|Tender Is the Night|The Old Man and the Sea|For Whom the Bell Tolls|A Farewell to Arms|The Sun Also Rises|Adventures of Huckleberry Finn|The Adventures of Tom Sawyer|Things Fall Apart|Norwegian Wood|Kafka on the Shore|Ficciones|The Handmaid's Tale|The Blind Assassin|The Remains of the Day|Never Let Me Go|Midnight's Children|My Name Is Red|Les Miserables|The Hunchback of Notre-Dame|The Stranger|The Plague|The Second Sex|The Name of the Rose|Invisible Cities|Frankenstein|Wuthering Heights|Jane Eyre|The Picture of Dorian Gray|The Hobbit|The Lord of the Rings|The Lion, the Witch and the Wardrobe|Murder on the Orient Express|And Then There Were None|The Hound of the Baskervilles|The Grapes of Wrath|Of Mice and Men|East of Eden|The Sound and the Fury|To Kill a Mockingbird|White Teeth|Half of a Yellow Sun|The House of the Spirits|Gitanjali|Palace Walk|The Unbearable Lightness of Being|Lolita|Pale Fire|The Golden Notebook|The Road|Blood Meridian|No Country for Old Men|Buddenbrooks|The Magic Mountain|Death in Venice|Steppenwolf|Siddhartha|The Tin Drum|In Search of Lost Time|The Count of Monte Cristo|The Three Musketeers|Twenty Thousand Leagues Under the Seas|Around the World in Eighty Days|The Time Machine|The War of the Worlds|Brave New World|Fahrenheit 451|Foundation|I, Robot|The Left Hand of Darkness|A Wizard of Earthsea|Do Androids Dream of Electric Sheep?|Slaughterhouse-Five|The Bell Jar|The Alchemist|My Brilliant Friend|Wolf Hall|Atonement|The God of Small Things|A Suitable Boy|Red Sorghum|The Vegetarian|Great Expectations|Oliver Twist|A Tale of Two Cities|Bleak House|Sense and Sensibility|Persuasion|Don Quixote|The Divine Comedy|The Odyssey|The Iliad|Hamlet|Macbeth|King Lear|Middlemarch|Madame Bovary|The Catcher in the Rye|Catch-22|On the Road|Dracula|Little Women|The Little Prince""".split("|")

FILMS = """Jaws|E.T. the Extra-Terrestrial|Schindler's List|2001: A Space Odyssey|The Shining|A Clockwork Orange|Psycho|Vertigo|Rear Window|Seven Samurai|Rashomon|Taxi Driver|Goodfellas|The Godfather|Apocalypse Now|Pulp Fiction|Kill Bill|Inception|Interstellar|The Dark Knight|Lady Bird|Barbie|Lost in Translation|La Dolce Vita|Persona|The Seventh Seal|All About My Mother|Parasite|Memories of Murder|Spirited Away|My Neighbor Totoro|Princess Mononoke|Cleo from 5 to 7|Breathless|The 400 Blows|In the Mood for Love|Chungking Express|Pather Panchali|The Hurt Locker|Zero Dark Thirty|Alien|Blade Runner|Gladiator|Top Gun|Titanic|Avatar|The Terminator|Heavenly Creatures|Pan's Labyrinth|The Shape of Water|Roma|Gravity|Children of Men|Birdman|The Revenant|Arrival|Dune|Sicario|The Grand Budapest Hotel|Moonrise Kingdom|There Will Be Blood|Magnolia|The Piano|The Power of the Dog|Do the Right Thing|Malcolm X|Crouching Tiger, Hidden Dragon|Brokeback Mountain|Unforgiven|Million Dollar Baby|The Good, the Bad and the Ugly|Once Upon a Time in the West|Mulholland Drive|Blue Velvet|Fight Club|Se7en|The Social Network|Zodiac|Citizen Kane|Sunset Boulevard|Some Like It Hot|Singin' in the Rain|The Wizard of Oz|Lawrence of Arabia|Amelie|Oldboy|Akira|Metropolis|Nosferatu|Bicycle Thieves|Tokyo Story|Stalker|Solaris|City of God|Amores Perros|The Matrix|Toy Story|Up|WALL-E|Ratatouille|Finding Nemo|Jurassic Park|Back to the Future|Raiders of the Lost Ark|The Exorcist|Rocky|Annie Hall|Chinatown|The Silence of the Lambs|Forrest Gump|Moonlight|Get Out|Everything Everywhere All at Once|Oppenheimer|Heat|Drive""".split("|")

ALBUMS = """Abbey Road|Revolver|Sgt. Pepper's Lonely Hearts Club Band|The Dark Side of the Moon|Wish You Were Here|The Wall|OK Computer|Kid A|In Rainbows|Nevermind|In Utero|Rumours|Led Zeppelin IV|Physical Graffiti|A Night at the Opera|Thriller|Purple Rain|Like a Prayer|Back to Black|Lemonade|1989|Folklore|To Pimp a Butterfly|Blonde|Channel Orange|Good Kid, M.A.A.D City|The Joshua Tree|Achtung Baby|London Calling|Parallel Lines|Is This It|Elephant|Funeral|Hot Fuss|Whatever People Say I Am, That's What I'm Not|Definitely Maybe|(What's the Story) Morning Glory?|Parklife|A Rush of Blood to the Head|Parachutes|Viva la Vida|Homogenic|Debut|Random Access Memories|Discovery|Homework|The Velvet Underground & Nico|Pet Sounds|Born to Run|Hunky Dory|The Rise and Fall of Ziggy Stardust|Low|Heroes|Station to Station|Highway 61 Revisited|Blonde on Blonde|Exile on Main St.|Sticky Fingers|Let It Bleed|Unknown Pleasures|Closer|The Queen Is Dead|Disintegration|Loveless|Screamadelica|Ten|Siamese Dream|Doolittle|Surfer Rosa|Different Class|Agaetis Byrjun|Fever to Tell|Turn On the Bright Lights|Illmatic|Ready to Die|The Miseducation of Lauryn Hill|Kind of Blue|A Love Supreme|Songs in the Key of Life|What's Going On|Master of Puppets|Paranoid""".split("|")

BANDS = """The Beatles|The Rolling Stones|Pink Floyd|Led Zeppelin|Queen|Radiohead|Nirvana|Fleetwood Mac|U2|The Clash|Blondie|The Strokes|The White Stripes|Arcade Fire|The Killers|Arctic Monkeys|Oasis|Blur|Coldplay|Daft Punk|The Velvet Underground|The Beach Boys|Joy Division|New Order|The Smiths|The Cure|My Bloody Valentine|Primal Scream|Pearl Jam|The Smashing Pumpkins|Pixies|The Stone Roses|Pulp|Sigur Ros|Yeah Yeah Yeahs|Interpol|Metallica|Black Sabbath|The Doors|The Who|The Kinks|Talking Heads|R.E.M.|Sonic Youth|Depeche Mode|Massive Attack|Portishead|Gorillaz|Muse|Foo Fighters|Red Hot Chili Peppers|Green Day|ABBA|Kraftwerk|Tame Impala|The National|Vampire Weekend|LCD Soundsystem|Franz Ferdinand|The xx|Bon Iver|Fleet Foxes|Beach House|Deftones""".split("|")

CLUBS = """Manchester United|Manchester City|Liverpool FC|Arsenal|Chelsea|Tottenham Hotspur|Real Madrid|Atletico Madrid|FC Barcelona|Sevilla FC|Valencia CF|Juventus|AC Milan|Inter Milan|AS Roma|SSC Napoli|Bayern Munich|Borussia Dortmund|Bayer Leverkusen|RB Leipzig|Paris Saint-Germain|Olympique de Marseille|Olympique Lyonnais|AS Monaco|Ajax|PSV Eindhoven|Feyenoord|Benfica|FC Porto|Sporting CP|Celtic|Rangers|Galatasaray|Fenerbahce|Besiktas|Boca Juniors|River Plate|Flamengo|Santos FC|Palmeiras|Corinthians|Club America|LA Galaxy|Inter Miami|Seattle Sounders|Toronto FC|Urawa Red Diamonds|Al Ahly|Zamalek|Kaizer Chiefs|Orlando Pirates|Anderlecht|Club Brugge|Red Star Belgrade|Dinamo Zagreb|Shakhtar Donetsk|Dynamo Kyiv|Olympiacos|Panathinaikos|FC Copenhagen""".split("|")

PRODUCTS = """iPhone|iPad|iPod|MacBook Air|Apple Watch|Walkman|PlayStation|PlayStation Portable|Xbox|Game Boy|Nintendo Switch|Wii|Kindle|Pixel|Chromecast|Galaxy Note|ThinkPad|Surface Pro|BlackBerry|Nokia 3310|Model T|Beetle|Prius|Civic|Corolla|Range Rover|Land Cruiser|Vespa|Concorde|A380|Segway|Roomba|Polaroid SX-70|Leica M3|Rubik's Cube|Tamagotchi|Furby|Etch A Sketch|Swiss Army Knife|Stratocaster|Les Paul|Moog synthesizer|Roland TR-808|Discman|Trinitron|Nespresso|Aeron chair|Panton Chair|Anglepoise lamp|Juicy Salif|Oculus Rift|HoloLens|GoPro Hero|Fitbit Charge|Raspberry Pi|Arduino Uno|Commodore 64|ZX Spectrum|Macintosh 128K|Amiga 500|Atari 2600|Sega Mega Drive|Dreamcast|Steam Deck""".split("|")

BUILDINGS = """the Eiffel Tower|the Sydney Opera House|the Empire State Building|the Burj Khalifa|the Guggenheim Museum Bilbao|the Sagrada Familia|Fallingwater|the Villa Savoye|the Louvre Pyramid|the Petronas Towers|the Shard|the Gherkin|the Centre Pompidou|the Walt Disney Concert Hall|Taipei 101|the Flatiron Building|the Chrysler Building|the Seagram Building|Casa Mila|the Cathedral of Brasilia|the Heydar Aliyev Center|the MAXXI Museum|the CCTV Headquarters|the Elbphilharmonie|the Reichstag dome|the Turning Torso|the City of Arts and Sciences|the Church of the Light|the Museum of Islamic Art|the Lotus Temple|the Space Needle|the Willis Tower|One World Trade Center|the Shanghai Tower|Marina Bay Sands|the Atomium|the Kunsthaus Graz|the Bosco Verticale|Habitat 67|the Dancing House|the Lloyd's Building|the Tate Modern""".split("|")

RIVERS = """the Nile|the Amazon River|the Yangtze|the Mississippi River|the Danube|the Rhine|the Volga|the Thames|the Seine|the Loire|the Elbe|the Oder|the Vistula|the Dnieper|the Po|the Tiber|the Ebro|the Tagus|the Douro|the Rhone|the Ganges|the Indus|the Brahmaputra|the Mekong|the Yellow River|the Congo River|the Niger River|the Zambezi|the Limpopo|the Orinoco|the Parana|the Colorado River|the Rio Grande|the St. Lawrence River|the Yukon River|the Murray River|the Euphrates|the Tigris|the Jordan River|the Shannon""".split("|")

ENTITIES = {
    "person": PEOPLE, "city": CITIES, "country": COUNTRIES, "language": LANGUAGES,
    "company": COMPANIES, "university": UNIVERSITIES, "book": BOOKS, "film": FILMS,
    "album": ALBUMS, "band": BANDS, "club": CLUBS, "product": PRODUCTS,
    "building": BUILDINGS, "river": RIVERS,
}

# --------------------------------------------------------------------------
# Closed vocabularies for terminal relations
# --------------------------------------------------------------------------
VOCAB = {
    "occupation": "novelist|physicist|chemist|film director|composer|architect|painter|photographer|journalist|diplomat|surgeon|economist|mathematician|philosopher|historian|sculptor|engineer|astronaut|chef|lawyer|actor|singer|footballer|tennis player|entrepreneur|software engineer|poet|playwright|biologist|astronomer".split("|"),
    "field": "quantum mechanics|organic chemistry|number theory|genetics|linguistics|neuroscience|astrophysics|marine biology|macroeconomics|art history|cryptography|robotics|climate science|epidemiology|archaeology|game theory|topology|immunology|materials science|computational linguistics".split("|"),
    "music_genre": "rock|jazz|hip hop|electronic|folk|punk|soul|pop|R&B|heavy metal|shoegaze|reggae|blues|country|ambient|funk|disco|grunge|indie rock|synth-pop".split("|"),
    "book_genre": "historical fiction|science fiction|fantasy|crime fiction|gothic fiction|satire|magical realism|tragedy|romance|adventure|dystopian fiction|psychological thriller|coming-of-age fiction|epic poetry|philosophical fiction".split("|"),
    "industry": "automotive|aerospace|semiconductor|telecommunications|retail|pharmaceutical|banking|media|video game|fashion|energy|food and beverage|publishing|music|biotechnology|logistics|insurance|consumer electronics|software|cosmetics".split("|"),
    "league": "Premier League|La Liga|Serie A|Bundesliga|Ligue 1|Eredivisie|Major League Soccer|Primeira Liga|Scottish Premiership|J1 League|Super Lig|Campeonato Brasileiro|Argentine Primera Division|Liga MX|Belgian Pro League|Super League Greece|Egyptian Premier League|South African Premiership".split("|"),
    "currency": "euro|yen|pound sterling|rupee|real|peso|won|yuan|rand|naira|krona|krone|zloty|forint|lira|ruble|shekel|dinar|dirham|baht|ringgit|rupiah|franc|shilling|birr|cedi|dong|taka".split("|"),
    "continent": "Africa|Asia|Europe|North America|South America|Oceania".split("|"),
    "lang_family": "Indo-European|Sino-Tibetan|Afroasiatic|Austronesian|Uralic|Turkic|Dravidian|Niger-Congo|Japonic|Koreanic|Kartvelian|Austroasiatic|Kra-Dai".split("|"),
    "script": "Latin|Cyrillic|Arabic|Devanagari|Greek|Hangul|Hebrew|Georgian|Armenian|Thai|Bengali|Tamil|Ge'ez|Kanji".split("|"),
    "sea": "Atlantic Ocean|Pacific Ocean|Indian Ocean|Arctic Ocean|Mediterranean Sea|Black Sea|Caspian Sea|Baltic Sea|North Sea|Red Sea|Persian Gulf|Gulf of Mexico|Caribbean Sea|South China Sea|East China Sea|Bay of Bengal|Arabian Sea|Adriatic Sea|Aegean Sea|Irish Sea|Gulf of Guinea|Celtic Sea|Tasman Sea|Bering Sea|Coral Sea".split("|"),
}
YEARS = {
    "year_book": (1600, 2022), "year_film": (1920, 2024),
    "year_univ": (1100, 1995), "year_building": (1880, 2022),
}

ALIASES = {
    "United States": ["United States", "USA", "US", "United States of America"],
    "United Kingdom": ["United Kingdom", "UK", "Britain"],
    "Massachusetts Institute of Technology": ["Massachusetts Institute of Technology", "MIT"],
    "California Institute of Technology": ["California Institute of Technology", "Caltech"],
    "New York City": ["New York City", "New York"],
    "Mandarin Chinese": ["Mandarin Chinese", "Mandarin"],
    "London School of Economics": ["London School of Economics", "LSE"],
    "Ho Chi Minh City": ["Ho Chi Minh City", "Saigon"],
    "Ronaldo Nazario": ["Ronaldo Nazario"],
    "pound sterling": ["pound sterling", "pound"],
}

# --------------------------------------------------------------------------
# Relations: subject type, object (entity type / vocab / year range),
# fact templates (one chosen per subject+relation, reused by updates),
# question templates (no fact wording copied), noun phrase for chaining.
# {s} subject, {o} object, {a} = "a"/"an" for object.
# --------------------------------------------------------------------------
R = {}


def rel(name, subj, obj, facts, qs, np=None):
    R[name] = dict(subj=subj, obj=obj, facts=facts, qs=qs, np=np)


# person (10)
rel("born_in", "person", "city",
    ["{s} was born in {o}.", "The birthplace of {s} is {o}.", "{o} is where {s} was born."],
    ["In which city was {s} born?", "What city does {s} come from originally?"],
    "the birthplace of {s}")
rel("citizenship", "person", "country",
    ["{s} is a citizen of {o}.", "{s} holds citizenship of {o}."],
    ["What nationality does {s} hold?", "Of which country is {s} a national?"],
    "the country of citizenship of {s}")
rel("mentor", "person", "person",
    ["{s} was mentored by {o}.", "{o} was the mentor of {s}.", "The mentor of {s} is {o}."],
    ["Who guided {s} as a mentor?", "Under whose mentorship did {s} develop?"],
    "the mentor of {s}")
rel("employer", "person", "company",
    ["{s} works for {o}.", "{s} is employed by {o}.", "The employer of {s} is {o}."],
    ["Which company does {s} work at?", "At what company is {s} on the payroll?"],
    "the employer of {s}")
rel("educated_at", "person", "university",
    ["{s} studied at {o}.", "{s} graduated from {o}.", "{o} is the alma mater of {s}."],
    ["Which university did {s} attend?", "Where did {s} go to university?"],
    "the alma mater of {s}")
rel("native_language", "person", "language",
    ["The native language of {s} is {o}.", "{s} speaks {o} as a first language."],
    ["What language did {s} grow up speaking?", "What is the mother tongue of {s}?"],
    "the mother tongue of {s}")
rel("plays_for", "person", "club",
    ["{s} plays for {o}.", "{s} is a player at {o}."],
    ["Which club does {s} turn out for?", "For what team does {s} play?"],
    "the team that {s} plays for")
rel("residence", "person", "city",
    ["{s} currently lives in {o}.", "{s} resides in {o}."],
    ["In which city does {s} live now?", "Where is {s} living these days?"],
    "the city where {s} lives")
rel("occupation", "person", "occupation",
    ["{s} works as {a} {o}.", "The occupation of {s} is {o}.", "By profession, {s} is {a} {o}."],
    ["What does {s} do for a living?", "What is the profession of {s}?"])
rel("field", "person", "field",
    ["{s} specializes in {o}.", "{o} is the area of expertise of {s}."],
    ["What subject area is {s} an expert in?", "In what discipline does {s} specialise?"])

# book (5)
rel("author", "book", "person",
    ["{s} was written by {o}.", "{o} wrote {s}.", "The author of {s} is {o}."],
    ["Who wrote {s}?", "Which writer penned {s}?"],
    "the author of {s}")
rel("book_language", "book", "language",
    ["{s} was originally written in {o}.", "The original language of {s} is {o}."],
    ["In what language did {s} first appear?", "What language was {s} composed in?"],
    "the original language of {s}")
rel("publisher", "book", "company",
    ["{s} was published by {o}.", "{o} published {s}."],
    ["Which publishing house brought out {s}?", "Who is the publisher behind {s}?"],
    "the publisher of {s}")
rel("book_genre", "book", "book_genre",
    ["{s} is a work of {o}.", "The genre of {s} is {o}."],
    ["What kind of literature is {s} classed as?", "Which literary genre does {s} belong to?"])
rel("book_year", "book", "year_book",
    ["{s} was first published in {o}.", "{s} first appeared in print in {o}."],
    ["In what year did {s} come out?", "When was {s} first released to readers?"])

# film (5)
rel("director", "film", "person",
    ["{s} was directed by {o}.", "{o} directed {s}.", "The director of {s} is {o}."],
    ["Who directed {s}?", "Who was the filmmaker behind {s}?"],
    "the director of {s}")
rel("composer", "film", "person",
    ["The score of {s} was composed by {o}.", "{o} composed the music for {s}."],
    ["Who wrote the soundtrack music for {s}?", "Whose score accompanies {s}?"],
    "the composer of {s}")
rel("film_language", "film", "language",
    ["{s} is {a} {o}-language film.", "The original language of {s} is {o}."],
    ["What language is spoken in {s}?", "In which language was {s} made?"],
    "the language of {s}")
rel("studio", "film", "company",
    ["{s} was produced by {o}.", "{o} produced {s}."],
    ["Which studio made {s}?", "What company was behind the production of {s}?"],
    "the production company of {s}")
rel("film_year", "film", "year_film",
    ["{s} was released in {o}.", "{s} premiered in {o}."],
    ["In what year did {s} come out?", "When did {s} hit screens?"])

# album (3)
rel("performer", "album", "band",
    ["{s} is an album by {o}.", "{o} recorded {s}.", "The album {s} was made by {o}."],
    ["Which band recorded {s}?", "Who is the artist behind the record {s}?"],
    "the band behind {s}")
rel("label", "album", "company",
    ["{s} was released on the {o} label.", "The record label of {s} is {o}."],
    ["Which label put out {s}?", "What record company issued {s}?"],
    "the record label of {s}")
rel("album_genre", "album", "music_genre",
    ["{s} is {a} {o} album.", "The musical genre of {s} is {o}."],
    ["What style of music is {s}?", "Which genre does the record {s} fall into?"])

# band (3)
rel("formed_in", "band", "city",
    ["{s} was formed in {o}.", "{s} got together in {o}."],
    ["In which city did {s} start out?", "Where was {s} founded as a band?"],
    "the city where {s} formed")
rel("lead_singer", "band", "person",
    ["The lead singer of {s} is {o}.", "{o} is the lead vocalist of {s}.", "{o} fronts {s} as lead singer."],
    ["Who sings lead for {s}?", "Who is the frontperson of {s}?"],
    "the lead singer of {s}")
rel("band_genre", "band", "music_genre",
    ["{s} plays {o}.", "{s} is {a} {o} band."],
    ["What kind of music does {s} make?", "Which musical style is {s} known for?"])

# company (5)
rel("hq", "company", "city",
    ["{s} is headquartered in {o}.", "The headquarters of {s} are in {o}."],
    ["In which city does {s} have its head office?", "Where is {s} based?"],
    "the headquarters city of {s}")
rel("founder", "company", "person",
    ["{s} was founded by {o}.", "{o} founded {s}.", "The founder of {s} is {o}."],
    ["Who started {s}?", "Who set up {s}?"],
    "the founder of {s}")
rel("ceo", "company", "person",
    ["The chief executive of {s} is {o}.", "{o} is the CEO of {s}.", "{s} is led by chief executive {o}."],
    ["Who runs {s} as CEO?", "Who heads {s} day to day?"],
    "the CEO of {s}")
rel("industry", "company", "industry",
    ["{s} operates in the {o} industry.", "{s} is {a} {o} company."],
    ["What sector is {s} in?", "In which industry does {s} do business?"])
rel("parent", "company", "company",
    ["{s} is a subsidiary of {o}.", "{s} is owned by {o}.", "{o} owns {s}."],
    ["Which company owns {s}?", "What is the parent company of {s}?"],
    "the parent company of {s}")

# club (3)
rel("home_city", "club", "city",
    ["{s} plays its home games in {o}.", "{s} is a football club based in {o}."],
    ["Which city is home to {s}?", "Where does {s} play at home?"],
    "the home city of {s}")
rel("head_coach", "club", "person",
    ["{s} is coached by {o}.", "The head coach of {s} is {o}.", "{o} manages {s}."],
    ["Who is in charge of {s} as head coach?", "Who coaches {s}?"],
    "the head coach of {s}")
rel("league", "club", "league",
    ["{s} competes in the {o}.", "{s} is a member of the {o}."],
    ["Which league does {s} play in?", "In what competition does {s} take part?"])

# university (3)
rel("univ_city", "university", "city",
    ["{s} is located in {o}.", "{s} has its main campus in {o}."],
    ["In which city is {s}?", "Where is {s} situated?"],
    "the city that hosts {s}")
rel("univ_president", "university", "person",
    ["The president of {s} is {o}.", "{o} leads {s} as its president."],
    ["Who is the head of {s}?", "Who presides over {s}?"],
    "the president of {s}")
rel("univ_year", "university", "year_univ",
    ["{s} was established in {o}.", "{s} was founded in {o}."],
    ["When did {s} open its doors?", "In what year did {s} come into being?"])

# city (2)
rel("city_country", "city", "country",
    ["{s} is a city in {o}.", "{s} is located in {o}."],
    ["Which country is {s} in?", "In what country can {s} be found?"],
    "the country where {s} lies")
rel("mayor", "city", "person",
    ["The mayor of {s} is {o}.", "{o} serves as mayor of {s}."],
    ["Who runs the city government of {s}?", "Who holds the mayoralty of {s}?"],
    "the mayor of {s}")

# country (5)
rel("capital", "country", "city",
    ["The capital of {s} is {o}.", "{o} is the capital of {s}."],
    ["Which city serves as the seat of government of {s}?", "What is the capital city of {s}?"],
    "the capital of {s}")
rel("official_language", "country", "language",
    ["The official language of {s} is {o}.", "{o} is the official language of {s}."],
    ["What language has official status in {s}?", "Which language is official in {s}?"],
    "the official language of {s}")
rel("head_of_state", "country", "person",
    ["The head of state of {s} is {o}.", "{o} is the head of state of {s}."],
    ["Who holds the highest office in {s}?", "Who is the head of state in {s}?"],
    "the head of state of {s}")
rel("currency", "country", "currency",
    ["The currency of {s} is the {o}.", "{s} uses the {o} as its currency."],
    ["What money is used in {s}?", "Which currency do people pay with in {s}?"])
rel("continent", "country", "continent",
    ["{s} is a country in {o}.", "{s} lies on the continent of {o}."],
    ["On which continent is {s}?", "Which continent is {s} part of?"])

# language (2)
rel("lang_family", "language", "lang_family",
    ["{s} belongs to the {o} language family.", "{s} is {a} {o} language."],
    ["To which language family does {s} belong?", "What family of languages includes {s}?"])
rel("script", "language", "script",
    ["{s} is written in the {o} script.", "The writing system of {s} is {o}."],
    ["What script is used to write {s}?", "Which alphabet or script does {s} use?"])

# product (3)
rel("manufacturer", "product", "company",
    ["{s} is made by {o}.", "{o} manufactures {s}.", "The manufacturer of {s} is {o}."],
    ["Which company produces {s}?", "Who makes {s}?"],
    "the maker of {s}")
rel("designer", "product", "person",
    ["{s} was designed by {o}.", "{o} designed {s}."],
    ["Who came up with the design of {s}?", "Which designer is credited with {s}?"],
    "the designer of {s}")
rel("product_country", "product", "country",
    ["{s} is manufactured in {o}.", "{s} is produced in {o}."],
    ["In which country is {s} built?", "Where is {s} made, country-wise?"],
    "the country where {s} is built")

# building (3)
rel("building_city", "building", "city",
    ["{s} stands in {o}.", "{s} is a landmark in {o}."],
    ["In which city can {s} be visited?", "Where is {s}?"],
    "the city where {s} stands")
rel("architect", "building", "person",
    ["{s} was designed by the architect {o}.", "The architect of {s} was {o}."],
    ["Which architect drew up the plans for {s}?", "Who was the architect behind {s}?"],
    "the architect of {s}")
rel("building_year", "building", "year_building",
    ["{s} was completed in {o}.", "Construction of {s} finished in {o}."],
    ["When was {s} finished?", "In what year was {s} built?"])

# river (2)
rel("river_country", "river", "country",
    ["{s} flows through {o}.", "{s} is a river in {o}."],
    ["Which country does {s} run through?", "In what country is {s}?"],
    "the country {s} flows through")
rel("mouth", "river", "sea",
    ["{s} empties into the {o}.", "The mouth of {s} is at the {o}."],
    ["Into which body of water does {s} drain?", "Where does {s} end up flowing into?"])

ENTITY_TYPES = set(ENTITIES)
# Chaining pairs that would read oddly or nearly loop back.
FORBIDDEN = {("capital", "city_country"), ("city_country", "capital"),
             ("parent", "parent"), ("mentor", "mentor")}

N_UPDATED = 160
N_TWICE = 30
N_SINGLE = 50
N_TWO_HOP = 70
N_THREE_HOP = 30
PERSON_DROP = 3  # each person lacks this many of their 10 relations


def cap(x):
    return x[0].upper() + x[1:]


def article(o):
    return "an" if o[0].lower() in "aeiou" else "a"


def pool(objtype):
    if objtype in ENTITIES:
        return ENTITIES[objtype]
    if objtype in VOCAB:
        return VOCAB[objtype]
    lo, hi = YEARS[objtype]
    return [str(y) for y in range(lo, hi + 1)]


def render_fact(tpl, s, o):
    return cap(tpl.format(s=s, o=o, a=article(o)))


def main():
    # name -> type, names unique across all types
    etype = {}
    for t, names in ENTITIES.items():
        for n in names:
            assert n not in etype, "duplicate entity name %r" % n
            etype[n] = t
    rels_by_type = {}
    for r, d in R.items():
        rels_by_type.setdefault(d["subj"], []).append(r)

    # ---- base facts ---------------------------------------------------------
    events = []  # dict(s, r, o, t, tpl)
    tpl_of = {}
    for t, names in ENTITIES.items():
        for s in names:
            rels = list(rels_by_type.get(t, []))
            if t == "person":
                rng.shuffle(rels)
                rels = sorted(rels[PERSON_DROP:], key=list(R).index)
            for r in rels:
                choices = [v for v in pool(R[r]["obj"]) if v != s]
                o = rng.choice(choices)
                tpl_of[(s, r)] = rng.choice(R[r]["facts"])
                events.append(dict(s=s, r=r, o=o, t=rng.random()))

    base_index = {(e["s"], e["r"]): e for e in events}

    # ---- updates -------------------------------------------------------------
    # spread over relations, bias toward entity-valued ones (they drive chains)
    by_rel = {}
    for (s, r) in base_index:
        by_rel.setdefault(r, []).append((s, r))
    for r in by_rel:
        rng.shuffle(by_rel[r])
    ent_rels = [r for r in R if R[r]["obj"] in ENTITY_TYPES]
    term_rels = [r for r in R if R[r]["obj"] not in ENTITY_TYPES]
    chosen = []
    targets = [(ent_rels, 118), (term_rels, N_UPDATED - 118)]
    for rels, k in targets:
        got = 0
        i = 0
        order = list(rels)
        rng.shuffle(order)
        while got < k:
            r = order[i % len(order)]
            i += 1
            if by_rel[r]:
                chosen.append(by_rel[r].pop())
                got += 1
    rng.shuffle(chosen)
    twice = set(chosen[:N_TWICE])
    history_vals = {}
    for (s, r) in chosen:
        e0 = base_index[(s, r)]
        e0["t"] = rng.uniform(0.0, 0.75)
        seen = [e0["o"]]
        t_prev = e0["t"]
        for _ in range(2 if (s, r) in twice else 1):
            # sometimes right after, sometimes far later
            if rng.random() < 0.3:
                t_new = t_prev + (1 - t_prev) * rng.uniform(0.01, 0.15)
            else:
                t_new = t_prev + (1 - t_prev) * rng.uniform(0.3, 0.95)
            choices = [v for v in pool(R[r]["obj"]) if v != s and v not in seen]
            o = rng.choice(choices)
            seen.append(o)
            events.append(dict(s=s, r=r, o=o, t=t_new))
            t_prev = t_new
        history_vals[(s, r)] = seen

    events.sort(key=lambda e: e["t"])
    facts = []
    history = {}
    fact_text = {}
    for i, e in enumerate(events):
        txt = render_fact(tpl_of[(e["s"], e["r"])], e["s"], e["o"])
        facts.append("%d. %s" % (i, txt))
        history.setdefault((e["s"], e["r"]), []).append(e["o"])
        fact_text[(e["s"], e["r"], e["o"])] = txt
    cur = {k: v[-1] for k, v in history.items()}
    updated = {k for k, v in history.items() if len(v) > 1}
    rels_of = {}
    for (s, r) in history:
        rels_of.setdefault(s, []).append(r)
    for s in rels_of:
        rels_of[s].sort(key=list(R).index)

    def answers_for(v):
        return list(ALIASES.get(v, [v]))

    # ---- single-hop ----------------------------------------------------------
    sh_pool = sorted(updated, key=lambda k: (k[1], k[0]))
    rng.shuffle(sh_pool)
    tw = [k for k in sh_pool if len(history[k]) == 3]
    on = [k for k in sh_pool if len(history[k]) == 2]
    picked = tw[:15]
    used_rel = {}
    for k in picked:
        used_rel[k[1]] = used_rel.get(k[1], 0) + 1
    for k in on:
        if len(picked) >= N_SINGLE:
            break
        if used_rel.get(k[1], 0) >= 2:
            continue
        picked.append(k)
        used_rel[k[1]] = used_rel.get(k[1], 0) + 1
    for k in on:
        if len(picked) >= N_SINGLE:
            break
        if k not in picked:
            picked.append(k)
    single = []
    for (s, r) in picked:
        gold = cur[(s, r)]
        ans = answers_for(gold)
        old = [v for v in history[(s, r)][:-1] if v not in ans]
        q = cap(rng.choice(R[r]["qs"]).format(s=s))
        single.append(dict(q=q, answers=ans, outdated=old,
                           _s=s, _r=r))

    # ---- multi-hop -----------------------------------------------------------
    def reach(start, path):
        front = {start}
        for r in path:
            nxt = set()
            for e in front:
                nxt.update(history.get((e, r), []))
            front = nxt
        return front

    def is_ent(r):
        return R[r]["obj"] in ENTITY_TYPES

    cands = {2: [], 3: []}
    for start in etype:
        for r1 in rels_of.get(start, []):
            if not is_ent(r1):
                continue
            v1 = cur[(start, r1)]
            for r2 in rels_of.get(v1, []):
                if (r1, r2) in FORBIDDEN:
                    continue
                v2 = cur[(v1, r2)]
                if v2 in (start, v1):
                    continue
                cands[2].append((start, (r1, r2)))
                if not is_ent(r2):
                    continue
                for r3 in rels_of.get(v2, []):
                    if (r2, r3) in FORBIDDEN:
                        continue
                    v3 = cur[(v2, r3)]
                    if v3 in (start, v1, v2):
                        continue
                    cands[3].append((start, (r1, r2, r3)))

    def analyse(start, path):
        nodes = [start]
        hops = []
        for r in path:
            hops.append((nodes[-1], r))
            nodes.append(cur[(nodes[-1], r)])
        upd = [i for i, h in enumerate(hops) if h in updated]
        if not upd:
            return None
        gold = nodes[-1]
        ans = answers_for(gold)
        outdated = sorted(reach(start, path) - set(ans))
        if not outdated:
            return None
        # outdated intermediate whose own next-hop fact exists
        flag = False
        for i in upd:
            if i < len(path) - 1:
                for old in history[hops[i]][:-1]:
                    if (old, path[i + 1]) in history:
                        flag = True
        return dict(nodes=nodes, hops=hops, upd=upd, gold=gold, ans=ans,
                    outdated=outdated, flag=flag)

    def select(n, hops_n, flag_quota):
        groups = {}
        for start, path in cands[hops_n]:
            groups.setdefault(path, []).append(start)
        keys = sorted(groups)
        rng.shuffle(keys)
        for k in keys:
            rng.shuffle(groups[k])
        out = []
        for pass_flag in (True, False):
            progress = True
            while len(out) < n and progress:
                progress = False
                for k in keys:
                    if len(out) >= n or (pass_flag and sum(c["flag"] for c in out) >= flag_quota):
                        break
                    while groups[k]:
                        start = groups[k].pop()
                        if start in used_start:
                            continue
                        a = analyse(start, k)
                        if a is None or (pass_flag and not a["flag"]):
                            continue
                        if any(pair_use.get(h, 0) >= 2 for i, h in enumerate(a["hops"]) if i in a["upd"]):
                            continue
                        if path_use.get(k, 0) >= 2:
                            continue
                        a["start"] = start
                        a["path"] = k
                        out.append(a)
                        used_start.add(start)
                        path_use[k] = path_use.get(k, 0) + 1
                        for i in a["upd"]:
                            pair_use[a["hops"][i]] = pair_use.get(a["hops"][i], 0) + 1
                        progress = True
                        break
            # refill groups for second pass (popped non-flag starts are lost otherwise)
            groups = {}
            for start, path in cands[hops_n]:
                groups.setdefault(path, []).append(start)
            for k in keys:
                rng.shuffle(groups[k])
        return out

    used_start = set()
    pair_use = {}
    path_use = {}
    three = select(N_THREE_HOP, 3, 15)
    two = select(N_TWO_HOP, 2, 35)

    multi = []
    for a in two + three:
        np_ = a["start"]
        for r in a["path"][:-1]:
            np_ = R[r]["np"].format(s=np_)
        q = cap(rng.choice(R[a["path"][-1]]["qs"]).format(s=np_))
        multi.append(dict(q=q, answers=a["ans"], outdated=a["outdated"],
                          hops=len(a["path"]), _start=a["start"],
                          _path=list(a["path"]), _flag=a["flag"]))

    # ---- validation ------------------------------------------------------------
    # serials consecutive and text intact
    for i, f in enumerate(facts):
        assert f.startswith("%d. " % i), f
    texts = [f.split(". ", 1)[1] for f in facts]
    assert len(set(texts)) == len(texts), "duplicate fact text"
    text_set = set(texts)
    # newest value per pair re-derived from serial order
    newest = {}
    for e in events:
        newest[(e["s"], e["r"])] = e["o"]
    assert newest == cur
    n_upd = sum(1 for k in history if len(history[k]) > 1)
    n_twice = sum(1 for k in history if len(history[k]) > 2)
    assert n_upd == N_UPDATED and n_twice == N_TWICE, (n_upd, n_twice)
    assert len(single) == N_SINGLE
    qset = set()
    for x in single:
        k = (x["_s"], x["_r"])
        assert k in updated
        assert newest[k] in x["answers"]
        assert fact_text[(k[0], k[1], newest[k])] in text_set
        assert x["outdated"] and not set(x["outdated"]) & set(x["answers"])
        assert x["q"] not in qset
        qset.add(x["q"])
    assert sum(1 for x in multi if x["hops"] == 2) == N_TWO_HOP
    assert sum(1 for x in multi if x["hops"] == 3) == N_THREE_HOP
    for x in multi:
        node = x["_start"]
        any_upd = False
        for r in x["_path"]:
            assert (node, r) in newest, (node, r)
            v = newest[(node, r)]
            assert fact_text[(node, r, v)] in text_set
            any_upd = any_upd or (node, r) in updated
            node = v
        assert any_upd
        assert node in x["answers"]
        assert x["outdated"] and not set(x["outdated"]) & set(x["answers"])
        assert x["q"] not in qset
        qset.add(x["q"])
    n_flag = sum(1 for x in multi if x["_flag"])
    assert n_flag >= 40, n_flag
    # vocab values never collide with entity names
    for t, vals in VOCAB.items():
        if t == "script":  # script names deliberately share language names
            continue
        for v in vals:
            assert v not in etype, v
    assert len(R) >= 30

    out = dict(
        facts=facts,
        single_hop=[dict(q=x["q"], answers=x["answers"], outdated=x["outdated"]) for x in single],
        multi_hop=[dict(q=x["q"], answers=x["answers"], outdated=x["outdated"], hops=x["hops"]) for x in multi],
    )
    with open(os.path.join(HERE, "set4.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print("relations:", len(R))
    print("facts:", len(facts))
    print("updated pairs:", n_upd, "twice:", n_twice)
    print("single_hop:", len(single), "multi_hop:", len(multi),
          "(2-hop %d, 3-hop %d)" % (N_TWO_HOP, N_THREE_HOP))
    print("chains with outdated intermediate that has its own next hop:", n_flag)
    print("validation passed")


if __name__ == "__main__":
    main()
