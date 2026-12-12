#!/usr/bin/env python3
"""Generator for set6.json: a blind, held-out FactConsolidation-style test set.

Standard library only. Fixed seed. Running it rebuilds set6.json byte for byte
and rewrites README6.md. Run as:  python3 -I generate6.py
"""
import json
import math
import os
import random
import unicodedata

SEED = 20261212
N_FACTS = 6000
N_SINGLE = 60
N_TWO = 80
N_THREE = 40
N_UPDATED = 160
N_TWICE = 30
N_SECONDARY = 10
HERE = os.path.dirname(os.path.abspath(__file__))

# --------------------------------------------------------------------------
# Entity tables (hand-written). A lowercase "the " prefix marks an article
# that is used in running text but is not part of the answer string. For
# occupations the prefix is "a " / "an ".
# --------------------------------------------------------------------------
ENT = {}

ENT["person"] = """
Albert Einstein; Marie Curie; Isaac Newton; Charles Darwin; Nikola Tesla; Galileo Galilei; Stephen Hawking;
Ada Lovelace; Alan Turing; Niels Bohr; Richard Feynman; Rosalind Franklin; Louis Pasteur; Carl Sagan;
Jane Goodall; Max Planck; Gregor Mendel; Dmitri Mendeleev; Johannes Kepler; Michael Faraday;
Srinivasa Ramanujan; Emmy Noether; Enrico Fermi; Werner Heisenberg; Erwin Schrödinger; Thomas Edison;
Alexander Fleming; Tim Berners-Lee; Grace Hopper; Katherine Johnson; Linus Pauling; Rachel Carson;
Edwin Hubble; Leonhard Euler; Carl Friedrich Gauss; Blaise Pascal; Sigmund Freud; Carl Jung; Noam Chomsky;
William Shakespeare; Jane Austen; Charles Dickens; Leo Tolstoy; Fyodor Dostoevsky; Mark Twain;
Virginia Woolf; Ernest Hemingway; Gabriel García Márquez; Haruki Murakami; Toni Morrison; George Orwell;
Franz Kafka; James Joyce; Agatha Christie; J. K. Rowling; Stephen King; Chinua Achebe; Rabindranath Tagore;
Pablo Neruda; Emily Dickinson; Oscar Wilde; Victor Hugo; Jorge Luis Borges; Margaret Atwood; Salman Rushdie;
Maya Angelou; Dante Alighieri; Miguel de Cervantes; Johann Wolfgang von Goethe; Arundhati Roy;
Kazuo Ishiguro; Umberto Eco; Italo Calvino; Sylvia Plath; J. R. R. Tolkien; Isaac Asimov; Ursula K. Le Guin;
Albert Camus; Simone de Beauvoir; Orhan Pamuk; Naguib Mahfouz; Wole Soyinka; Isabel Allende; Milan Kundera;
Herman Melville; Edgar Allan Poe; Mary Shelley; Charlotte Brontë; Anton Chekhov; Alexander Pushkin;
Wolfgang Amadeus Mozart; Ludwig van Beethoven; Johann Sebastian Bach; Frédéric Chopin; Pyotr Tchaikovsky;
Elvis Presley; Bob Dylan; David Bowie; Freddie Mercury; Michael Jackson; Madonna; Beyoncé; Taylor Swift;
Adele; Bob Marley; Aretha Franklin; Louis Armstrong; Miles Davis; John Lennon; Paul McCartney;
Whitney Houston; Jimi Hendrix; Ella Fitzgerald; Leonard Cohen; Shakira; Rihanna; Ed Sheeran; Lady Gaga;
Bruce Springsteen; Stevie Wonder; Nina Simone; Johnny Cash; Dolly Parton; Luciano Pavarotti; Maria Callas;
Ravi Shankar; A. R. Rahman; Yo-Yo Ma; Billie Eilish; Kendrick Lamar; Elton John; Mick Jagger; Kurt Cobain;
Céline Dion; Frank Sinatra; Tina Turner; Björk;
Leonardo da Vinci; Michelangelo; Pablo Picasso; Vincent van Gogh; Claude Monet; Frida Kahlo; Salvador Dalí;
Rembrandt; Andy Warhol; Georgia O'Keeffe; Henri Matisse; Gustav Klimt; Johannes Vermeer; Edvard Munch;
Diego Rivera; Jackson Pollock; Banksy; Auguste Rodin; Frank Lloyd Wright; Zaha Hadid; Antoni Gaudí;
Le Corbusier; Coco Chanel; Paul Cézanne; Katsushika Hokusai;
Alfred Hitchcock; Steven Spielberg; Martin Scorsese; Akira Kurosawa; Stanley Kubrick; Quentin Tarantino;
Christopher Nolan; Greta Gerwig; Hayao Miyazaki; Charlie Chaplin; Meryl Streep; Marilyn Monroe;
Audrey Hepburn; Tom Hanks; Leonardo DiCaprio; Denzel Washington; Cate Blanchett; Robert De Niro; Al Pacino;
Morgan Freeman; Shah Rukh Khan; Jackie Chan; Bruce Lee; Penélope Cruz; Sophia Loren; Ingmar Bergman;
Federico Fellini; Satyajit Ray; Bong Joon-ho; Pedro Almodóvar; Orson Welles; Francis Ford Coppola;
Sofia Coppola; Wes Anderson; Keanu Reeves; Scarlett Johansson; Natalie Portman; Viola Davis;
Anthony Hopkins; Judi Dench; Paris Hilton; Sydney Pollack; Orlando Bloom; Emma Watson; Kate Winslet;
Brad Pitt; Angelina Jolie; Julia Roberts; Will Smith; Tom Cruise; Nicole Kidman; Hugh Jackman;
Lionel Messi; Cristiano Ronaldo; Pelé; Diego Maradona; Serena Williams; Roger Federer; Rafael Nadal;
Novak Djokovic; Usain Bolt; Michael Jordan; LeBron James; Muhammad Ali; Michael Phelps; Simone Biles;
Tiger Woods; Sachin Tendulkar; Virat Kohli; Lewis Hamilton; Michael Schumacher; Ayrton Senna; Naomi Osaka;
Megan Rapinoe; Zinedine Zidane; David Beckham; Kobe Bryant; Tom Brady; Babe Ruth; Jesse Owens;
Nadia Comăneci; Martina Navratilova; Billie Jean King; Magnus Carlsen; Garry Kasparov; Eliud Kipchoge;
Mo Farah; Kylian Mbappé; Neymar; Wayne Gretzky; Shaquille O'Neal; Venus Williams; Steffi Graf;
Max Verstappen; Jonah Lomu; Don Bradman; Yuna Kim;
Nelson Mandela; Mahatma Gandhi; Abraham Lincoln; George Washington; Winston Churchill; Queen Victoria;
Napoleon Bonaparte; Julius Caesar; Cleopatra; Alexander the Great; Genghis Khan; Martin Luther King Jr;
Barack Obama; Angela Merkel; Margaret Thatcher; Indira Gandhi; Jawaharlal Nehru; Franklin D. Roosevelt;
John F. Kennedy; Simón Bolívar; Che Guevara; Joan of Arc; Catherine the Great; Elizabeth I;
Mustafa Kemal Atatürk; Kofi Annan; Desmond Tutu; Malala Yousafzai; Mother Teresa; Christopher Columbus;
Marco Polo; Ferdinand Magellan; Neil Armstrong; Yuri Gagarin; Amelia Earhart; Florence Nightingale;
Confucius; Socrates; Plato; Aristotle; Immanuel Kant; Friedrich Nietzsche; Karl Marx; Adam Smith;
John Maynard Keynes; Thomas Jefferson; Benjamin Franklin; Theodore Roosevelt; Charles de Gaulle;
Otto von Bismarck; Peter the Great; Suleiman the Magnificent; Ashoka; Akbar; Sun Yat-sen; Lee Kuan Yew;
Jacinda Ardern; Ellen Johnson Sirleaf; Golda Meir; Eva Perón; Fidel Castro; Harriet Tubman; Rosa Parks;
Frederick Douglass; Helen Keller; Anne Frank; Edmund Hillary; Tenzing Norgay; Roald Amundsen;
Ernest Shackleton; Jacques Cousteau; David Attenborough;
Steve Jobs; Bill Gates; Elon Musk; Jeff Bezos; Warren Buffett; Oprah Winfrey; Henry Ford; Walt Disney;
Mark Zuckerberg; Jack Ma; Richard Branson; Ratan Tata; Indra Nooyi; Larry Page; Sergey Brin; Satya Nadella;
Tim Cook; Sheryl Sandberg; Akio Morita; Enzo Ferrari; Estée Lauder; Howard Schultz; Phil Knight;
Ingvar Kamprad; Andrew Carnegie; John D. Rockefeller; Soichiro Honda; Gordon Ramsay; Julia Child;
Anthony Bourdain; Jamie Oliver
"""

ENT["city"] = """
Paris; London; Tokyo; New York City; Berlin; Rome; Madrid; Moscow; Beijing; Shanghai; Mumbai; Delhi; Cairo;
Istanbul; Sydney; Melbourne; Toronto; Vancouver; Los Angeles; Chicago; Houston; San Francisco; Boston;
Seattle; Miami; Philadelphia; Mexico City; Buenos Aires; São Paulo; Rio de Janeiro; Lima; Bogotá; Santiago;
Havana; Lagos; Nairobi; Johannesburg; Cape Town; Casablanca; Addis Ababa; Accra; Dakar; Dubai; Riyadh;
Tehran; Baghdad; Jerusalem; Karachi; Lahore; Dhaka; Kolkata; Bangalore; Chennai; Bangkok; Singapore;
Kuala Lumpur; Jakarta; Manila; Hanoi; Seoul; Osaka; Kyoto; Hong Kong; Taipei; Amsterdam; Brussels; Vienna;
Zurich; Geneva; Prague; Budapest; Warsaw; Stockholm; Oslo; Copenhagen; Helsinki; Dublin; Edinburgh; Lisbon;
Barcelona; Milan; Venice; Florence; Naples; Athens; Munich; Hamburg; Frankfurt; Saint Petersburg; Kyiv;
Bucharest; Belgrade; Reykjavik; Montreal; Auckland; Wellington; Perth; Adelaide; Darwin; Victoria;
Alexandria; Marrakesh; Tunis; Kathmandu; Colombo; Tashkent; Almaty; Ulaanbaatar; Honolulu; New Orleans;
Detroit; Atlanta; Denver; Dallas; Austin; Orlando; Jackson; Columbus; Las Vegas; Nashville; Memphis;
Oxford; Cambridge; Manchester; Liverpool; Glasgow; Lyon; Marseille; Bordeaux; Seville; Valencia; Porto;
Turin; Kraków; Salzburg; Bruges; Antwerp; Rotterdam; Cologne; Dresden; Quebec City; Cusco; Cartagena;
Montevideo; Samarkand; Timbuktu
"""

ENT["country"] = """
France; Germany; Italy; Spain; Portugal; the United Kingdom; Ireland; the Netherlands; Belgium; Switzerland;
Austria; Sweden; Norway; Denmark; Finland; Iceland; Poland; the Czech Republic; Hungary; Greece; Turkey; Russia;
Ukraine; Romania; Egypt; Morocco; Nigeria; Kenya; Ethiopia; Ghana; Senegal; South Africa; Tanzania; Chad;
Algeria; Saudi Arabia; Iran; Iraq; Israel; Jordan; the United Arab Emirates; India; Pakistan; Bangladesh;
Sri Lanka; Nepal; China; Japan; South Korea; Mongolia; Thailand; Vietnam; Malaysia; Indonesia; the Philippines;
Australia; New Zealand; Canada; the United States; Mexico; Cuba; Jamaica; Colombia; Venezuela; Peru; Brazil;
Argentina; Chile; Uruguay; Bolivia; Ecuador; Georgia; Kazakhstan; Uzbekistan; Qatar; Lebanon; Tunisia;
Croatia; Serbia; Bulgaria; Estonia; Luxembourg; Fiji; Madagascar; Costa Rica; Panama
"""

ENT["company"] = """
Apple; Microsoft; Google; Amazon; Meta; Tesla; IBM; Intel; Nvidia; Samsung; Sony; Toyota; Honda; Nissan;
Volkswagen; BMW; Mercedes-Benz; Ford; General Motors; General Electric; General Dynamics; General Mills;
Ferrari; Volvo; Hyundai; Tata Motors; Tata Steel; Mitsubishi Motors; Mitsubishi Electric; Siemens; Bosch;
Philips; Nokia; Ericsson; Huawei; Alibaba; Tencent; Xiaomi; Lenovo; Panasonic; Canon; Nikon; Nintendo;
Netflix; Spotify; Airbnb; Uber; Oracle; Adobe; Cisco; Dell; Coca-Cola; PepsiCo; Nestlé; Unilever;
Procter & Gamble; McDonald's; Starbucks; Nike; Adidas; Puma; IKEA; Zara; H&M; LVMH; Gucci; Chanel; Rolex;
Lego; Walmart; Costco; Boeing; Airbus; Rolls-Royce; Shell; ExxonMobil; Chevron; Saudi Aramco; Gazprom;
Pfizer; Novartis; Roche; Bayer; Johnson & Johnson; AstraZeneca; Goldman Sachs; JPMorgan Chase; HSBC;
Barclays; Deutsche Bank; Visa; Mastercard; American Express; the Walt Disney Company; Warner Music Group;
Universal Pictures; Paramount Pictures; Columbia Pictures; Pixar; Studio Ghibli; Penguin Books;
HarperCollins; Macmillan Publishers; Oxford University Press; Random House; Sony Music;
Universal Music Group; Michelin; Heineken; Danone; L'Oréal; Infosys; Reliance Industries; Baidu; SoftBank;
Olympus; Montblanc; Red Bull; FedEx; DHL; Maersk; Vodafone
"""

ENT["university"] = """
Harvard University; Stanford University; the Massachusetts Institute of Technology; Yale University;
Princeton University; Columbia University; the University of Chicago; the University of Oxford;
the University of Cambridge; Imperial College London; the University of Edinburgh; Sorbonne University;
Heidelberg University; the Humboldt University of Berlin; ETH Zurich; the University of Bologna;
the University of Salamanca; the University of Tokyo; Kyoto University; Peking University; Tsinghua University;
Seoul National University; the National University of Singapore; the University of Delhi;
Jawaharlal Nehru University; the University of Cape Town; Cairo University; the University of Nairobi;
the University of São Paulo; the University of Buenos Aires; McGill University; the University of Toronto;
the University of Melbourne; the University of Sydney; the Australian National University; the University of Auckland;
Moscow State University; Charles University; Jagiellonian University; Uppsala University;
the University of Copenhagen; the University of Helsinki; Trinity College Dublin; Leiden University; KU Leuven;
the University of Vienna; Cornell University; Duke University; Johns Hopkins University;
the University of Michigan; the University of California, Berkeley; Carnegie Mellon University; Brown University;
Georgetown University; the London School of Economics; King's College London; the University of Texas at Austin;
Rockefeller University; the Hebrew University of Jerusalem; Tel Aviv University
"""

ENT["book"] = """
Pride and Prejudice; War and Peace; Crime and Punishment; Moby-Dick; Ulysses; Don Quixote;
One Hundred Years of Solitude; The Great Gatsby; To Kill a Mockingbird; Nineteen Eighty-Four;
Brave New World; The Catcher in the Rye; Anna Karenina; Madame Bovary; Les Misérables; Jane Eyre;
Wuthering Heights; Great Expectations; Frankenstein; Dracula; The Odyssey; The Divine Comedy; Hamlet;
Macbeth; The Hobbit; The Lord of the Rings; Dune; The Godfather; Jaws; Solaris; The Shining; Jurassic Park;
Psycho; Fight Club; Doctor Zhivago; Gone with the Wind; Lolita; Beloved; Things Fall Apart;
Midnight's Children; The Name of the Rose; The Trial; The Metamorphosis; The Stranger; The Little Prince;
Alice's Adventures in Wonderland; The Old Man and the Sea; Catch-22; Slaughterhouse-Five;
The Handmaid's Tale; Norwegian Wood; The Kite Runner; Life of Pi; The Alchemist; Siddhartha;
The Master and Margarita; Invisible Man; On the Road; Heart of Darkness; A Tale of Two Cities;
Robinson Crusoe; Gulliver's Travels; Treasure Island; The Picture of Dorian Gray; Mrs Dalloway;
The Sun Also Rises; East of Eden; The Grapes of Wrath; Fahrenheit 451; Foundation; Neuromancer;
The Remains of the Day; Never Let Me Go; The God of Small Things; Love in the Time of Cholera;
The Brothers Karamazov; Middlemarch; Rebecca; The Bell Jar; Oliver Twist
"""

ENT["film"] = """
Citizen Kane; Casablanca; Vertigo; Psycho; The Godfather; Jaws; Star Wars; Blade Runner; Alien; The Matrix;
Inception; Interstellar; Pulp Fiction; Goodfellas; Taxi Driver; Schindler's List; Forrest Gump; Titanic;
Avatar; Gladiator; The Dark Knight; Fight Club; The Shining; Jurassic Park; Dune; Solaris; Doctor Zhivago;
Gone with the Wind; Lawrence of Arabia; Seven Samurai; Rashomon; Spirited Away; Parasite; Amélie;
Cinema Paradiso; La Dolce Vita; Bicycle Thieves; The Seventh Seal; Metropolis; Chicago;
The Sound of Music; Singin' in the Rain; Some Like It Hot; Roman Holiday; Breakfast at Tiffany's;
The Wizard of Oz; Toy Story; Finding Nemo; The Lion King; Frozen; Back to the Future;
Raiders of the Lost Ark; The Silence of the Lambs; The Shawshank Redemption; The Green Mile; Braveheart;
Apocalypse Now; Full Metal Jacket; A Clockwork Orange; 2001: A Space Odyssey; The Big Lebowski; Fargo;
No Country for Old Men; There Will Be Blood; La La Land; Whiplash; Mad Max: Fury Road; Black Panther;
Oppenheimer; Barbie; Slumdog Millionaire; Lagaan; Crouching Tiger, Hidden Dragon; Oldboy; City of God;
Pan's Labyrinth; The Lives of Others; Life Is Beautiful; Rocky; Top Gun; Die Hard; The Terminator;
Ghostbusters; Home Alone; Notting Hill; The Truman Show
"""

ENT["team"] = """
Real Madrid; FC Barcelona; Manchester United; Manchester City; Liverpool FC; Arsenal; Chelsea FC;
Tottenham Hotspur; Bayern Munich; Borussia Dortmund; Juventus; AC Milan; Inter Milan; Paris Saint-Germain;
Ajax; Benfica; FC Porto; Celtic; Rangers FC; Boca Juniors; River Plate; Flamengo; Santos FC; Corinthians;
Galatasaray; Al Ahly; Kaizer Chiefs; the New York Yankees; the Boston Red Sox; the Los Angeles Dodgers;
the Chicago Cubs; the Los Angeles Lakers; the Boston Celtics; the Chicago Bulls;
the Golden State Warriors; the Miami Heat; the Dallas Cowboys; the New England Patriots;
the Green Bay Packers; the Toronto Maple Leafs; the Montreal Canadiens; the Mumbai Indians;
the Chennai Super Kings; the Kolkata Knight Riders; the All Blacks; the Springboks; the Yomiuri Giants;
the Hanshin Tigers; the Toronto Raptors; the San Antonio Spurs; the Pittsburgh Steelers;
the Seattle Seahawks; Atlético Madrid; Sevilla FC; AS Roma; Napoli; Olympique de Marseille; Sporting CP;
Club América; Shakhtar Donetsk
"""

ENT["band"] = """
The Beatles; The Rolling Stones; Led Zeppelin; Pink Floyd; Queen; The Who; Nirvana; Radiohead; U2;
Coldplay; ABBA; AC/DC; Metallica; Guns N' Roses; The Doors; Fleetwood Mac; The Beach Boys; the Eagles;
Genesis; Oasis; Blur; Pearl Jam; the Red Hot Chili Peppers; Daft Punk; Kraftwerk; BTS; Blackpink;
Arctic Monkeys; The Cure; The Clash; the Sex Pistols; Black Sabbath; Deep Purple; Iron Maiden; Rammstein;
Linkin Park; Green Day; the Foo Fighters; The Velvet Underground; Talking Heads; The Police; Dire Straits;
the Bee Gees; the Spice Girls; Depeche Mode; Joy Division; The Smiths; Tame Impala; Maroon 5;
the Buena Vista Social Club
"""

ENT["museum"] = """
the Louvre; the British Museum; the Prado Museum; the Uffizi Gallery; the Rijksmuseum;
the Hermitage Museum; the Metropolitan Museum of Art; the Museum of Modern Art; the Tate Modern;
the National Gallery; the Musée d'Orsay; the Guggenheim Museum; the Smithsonian Institution;
the Van Gogh Museum; the Acropolis Museum; the Egyptian Museum; the Pergamon Museum;
the Tokyo National Museum; the National Palace Museum; the Art Institute of Chicago; the Getty Center;
the Victoria and Albert Museum; the Reina Sofía Museum; the Centre Pompidou; the Rodin Museum;
the Picasso Museum; the Munch Museum; the Kunsthistorisches Museum; the Belvedere Palace;
the National Museum of Anthropology; the Natural History Museum; the Frida Kahlo Museum;
the Dalí Theatre-Museum
"""

ENT["painting"] = """
the Mona Lisa; The Starry Night; The Last Supper; Guernica; The Scream; Girl with a Pearl Earring;
The Night Watch; The Birth of Venus; The Persistence of Memory; Las Meninas; The Kiss; American Gothic;
Water Lilies; The Garden of Earthly Delights; The Great Wave off Kanagawa; Liberty Leading the People;
The Creation of Adam; Sunflowers; Café Terrace at Night; The Son of Man; Nighthawks; Whistler's Mother;
A Sunday Afternoon on the Island of La Grande Jatte; Impression, Sunrise; The Arnolfini Portrait;
The School of Athens; Les Demoiselles d'Avignon; The Raft of the Medusa; The Hay Wain; Olympia;
Luncheon of the Boating Party; The Two Fridas; Campbell's Soup Cans; The Third of May 1808;
Wanderer above the Sea of Fog; The Sleeping Gypsy; The Milkmaid; Bal du moulin de la Galette; Primavera;
The Ambassadors
"""

ENT["sport"] = """
football; cricket; tennis; basketball; baseball; rugby; golf; ice hockey; field hockey; volleyball;
table tennis; badminton; boxing; judo; karate; fencing; archery; swimming; rowing; cycling; chess; polo;
water polo; handball; squash; curling; surfing; snooker; sumo; wrestling; lacrosse; skiing; sailing; darts;
kabaddi; taekwondo
"""

ENT["language"] = """
English; French; Spanish; German; Italian; Portuguese; Russian; Mandarin; Cantonese; Japanese; Korean;
Arabic; Hindi; Bengali; Urdu; Tamil; Turkish; Persian; Hebrew; Greek; Latin; Dutch; Swedish; Polish;
Swahili; Zulu; Yoruba; Amharic; Thai; Vietnamese; Malay; Tagalog; Hungarian; Finnish; Icelandic; Welsh;
Basque; Quechua; Maori; Sanskrit
"""

ENT["airline"] = """
Lufthansa; Air France; British Airways; KLM; Emirates; Qatar Airways; Singapore Airlines; Cathay Pacific;
Qantas; Air India; Japan Airlines; All Nippon Airways; Korean Air; Turkish Airlines; Ethiopian Airlines;
Delta Air Lines; United Airlines; American Airlines; Air Canada; Aeroméxico; LATAM Airlines; Iberia;
Alitalia; Aeroflot; Ryanair; Southwest Airlines; Air New Zealand; Finnair; Swiss International Air Lines;
Thai Airways; Egyptair; Kenya Airways; South African Airways; Icelandair; Etihad Airways; Virgin Atlantic;
Scandinavian Airlines
"""

ENT["newspaper"] = """
The New York Times; The Washington Post; The Guardian; The Times; The Daily Telegraph;
the Financial Times; The Wall Street Journal; Le Monde; Le Figaro; El País; La Repubblica;
Corriere della Sera; Der Spiegel; Die Zeit; Frankfurter Allgemeine Zeitung; The Hindu; The Times of India;
the Asahi Shimbun; the Yomiuri Shimbun; China Daily; The Sydney Morning Herald; The Globe and Mail;
the Los Angeles Times; the Chicago Tribune; The Boston Globe; The Economist;
the South China Morning Post; Al-Ahram; Haaretz; Clarín; The Irish Times; The Straits Times;
the Toronto Star
"""

ENT["mountain"] = """
Mount Everest; K2; Kangchenjunga; Mont Blanc; the Matterhorn; Mount Kilimanjaro; Mount Fuji; Denali;
Aconcagua; Mount Elbrus; Mount Olympus; Mount Etna; Mount Vesuvius; Table Mountain; Mount Kenya;
Mount Rainier; Mount Whitney; the Eiger; Ben Nevis; Mount Kosciuszko; Mount Cook; Annapurna; Nanga Parbat;
Mount Ararat; Mount Sinai; Popocatépetl; Chimborazo; Mount Logan
"""

ENT["river"] = """
the Nile; the Amazon; the Danube; the Rhine; the Seine; the Thames; the Volga; the Ganges; the Indus;
the Yangtze; the Yellow River; the Mekong; the Mississippi; the Missouri; the Colorado River;
the Rio Grande; the Congo; the Niger; the Zambezi; the Euphrates; the Tigris; the Jordan River; the Tagus;
the Ebro; the Loire; the Elbe; the Vistula; the Dnieper; the Murray River; the Saint Lawrence River;
the Orinoco; the Brahmaputra; the Tiber
"""

ENT["dish"] = """
paella; sushi; ramen; pad thai; pho; goulash; moussaka; risotto; lasagne; ratatouille; coq au vin;
fish and chips; haggis; borscht; pierogi; wiener schnitzel; fondue; tagine; couscous; jollof rice; injera;
falafel; hummus; shawarma; biryani; butter chicken; masala dosa; kimchi; bibimbap; Peking duck; dim sum;
nasi goreng; laksa; ceviche; feijoada; poutine; mole poblano; gumbo; clam chowder; bouillabaisse; tiramisu;
pavlova; baklava; gazpacho; carbonara
"""

ENT["award"] = """
the Nobel Prize in Physics; the Nobel Prize in Literature; the Nobel Peace Prize;
the Nobel Prize in Chemistry; the Booker Prize; the Pulitzer Prize; the Fields Medal; the Turing Award;
the Abel Prize; the Palme d'Or; the Golden Lion; the Golden Bear; the Ballon d'Or; the Pritzker Prize;
the Templeton Prize; the Wolf Prize; the Prix Goncourt; the Cervantes Prize; the Kyoto Prize;
the Lasker Award; the Presidential Medal of Freedom; the Order of Merit; the Legion of Honour;
the Princess of Asturias Award; the Right Livelihood Award; the Sakharov Prize; the Hugo Award;
the Nebula Award
"""

ENT["occupation"] = """
a physicist; an architect; a surgeon; a journalist; a carpenter; a pilot; a chef; a lawyer; a teacher;
a farmer; a sculptor; a translator; a diplomat; a banker; an engineer; a librarian; a pharmacist;
a photographer; a novelist; a violin maker; a beekeeper; a cartographer; a goldsmith; a firefighter;
a midwife; a veterinarian; a watchmaker; an astronomer; an economist; a blacksmith; a tailor; a florist;
a geologist; an accountant; a locksmith; a shepherd; a lighthouse keeper; a sommelier; a glassblower;
a botanist
"""

ENT["instrument"] = """
the piano; the violin; the cello; the flute; the trumpet; the saxophone; the clarinet; the oboe; the harp;
the guitar; the banjo; the mandolin; the sitar; the tabla; the accordion; the harmonica; the trombone;
the tuba; the ukulele; the xylophone; the bassoon; the double bass; the viola; the lute; the harpsichord;
the didgeridoo; the koto; the erhu; the oud; the theremin; the French horn
"""

ENT["currency"] = """
the yen; the euro; the pound sterling; the US dollar; the rupee; the peso; the rand; the yuan; the ruble;
the dinar; the dirham; the shilling; the franc; the krona; the krone; the zloty; the forint; the baht;
the ringgit; the rupiah; the shekel; the naira; the cedi; the birr; the riyal; the koruna
"""

ENT["genre"] = """
jazz; blues; reggae; flamenco; techno; bossa nova; punk rock; hip hop; heavy metal; country music;
bluegrass; K-pop; disco; funk; gospel; ska; tango; samba; fado; grunge; synth-pop; trip hop; Afrobeat;
salsa; house music; folk rock; psychedelic rock
"""

ENT["continent"] = """
Europe; Asia; Africa; North America; South America; Oceania; Antarctica
"""

NOUN = {
    "person": "person", "city": "city", "country": "country", "company": "company",
    "university": "university", "book": "book", "film": "film", "team": "team", "band": "band",
    "museum": "museum", "painting": "painting", "sport": "sport", "language": "language",
    "airline": "airline", "newspaper": "newspaper", "mountain": "mountain", "river": "river",
    "dish": "dish", "award": "award", "instrument": "instrument", "genre": "genre",
}

ALIASES = {
    "United States": ["USA", "United States of America"],
    "United Kingdom": ["Britain", "Great Britain"],
    "New York City": ["New York", "NYC"],
    "football": ["soccer"],
    "table tennis": ["ping-pong"],
    "University of Oxford": ["Oxford University"],
    "University of Cambridge": ["Cambridge University"],
    "Mount Everest": ["Everest"],
    "Netherlands": ["Holland"],
    "Mona Lisa": ["La Gioconda"],
    "Nineteen Eighty-Four": ["1984"],
    "Mahatma Gandhi": ["Gandhi"],
    "Saint Petersburg": ["St. Petersburg", "St Petersburg"],
    "Czech Republic": ["Czechia"],
    "Walt Disney Company": ["Disney"],
    "pound sterling": ["pound"],
    "US dollar": ["dollar"],
    "Kyiv": ["Kiev"],
    "Mandarin": ["Mandarin Chinese"],
    "Liverpool FC": ["Liverpool"],
    "FC Barcelona": ["Barcelona"],
    "Chelsea FC": ["Chelsea"],
    "Matterhorn": ["Monte Cervino"],
    "Martin Luther King Jr": ["Martin Luther King"],
}

# --------------------------------------------------------------------------
# Relations. "@ id subject_type object_type", then
#   F = fact template(s)   (one is fixed per subject+relation pair)
#   Q = question template(s)
#   N = noun-phrase template(s), used to nest the relation inside a question
# --------------------------------------------------------------------------
REL_SPEC = """
@ p_born person city
F {s} was born in {o}.
F The birthplace of {s} is {o}.
Q where was {s} born?
Q in which city was {s} born?
Q which city is the birthplace of {s}?
Q what is {s}'s city of birth?
N the city where {s} was born
N the birthplace of {s}
N {s}'s birthplace

@ p_lives person city
Q what is the home city of {s}?
F {s} lives in {o}.
F The home city of {s} is {o}.
Q where does {s} live?
Q in which city does {s} live?
Q which city does {s} call home?
N the city where {s} lives
N the home city of {s}

@ p_citizen person country
Q what is the country of citizenship of {s}?
N the country of citizenship of {s}
F {s} is a citizen of {o}.
F {s} holds the citizenship of {o}.
Q which country is {s} a citizen of?
Q of which country is {s} a citizen?
Q what country's citizenship does {s} hold?
N the country of which {s} is a citizen
N the country whose citizenship {s} holds

@ p_studied person university
Q what is the alma mater of {s}?
N the alma mater of {s}
F {s} studied at {o}.
F {s} is a graduate of {o}.
Q where did {s} study?
Q which university did {s} graduate from?
Q at which university did {s} study?
N the university where {s} studied
N the university {s} graduated from

@ p_employer person company
F {s} works for {o}.
F {o} is the employer of {s}.
Q which company does {s} work for?
Q what company employs {s}?
Q who is {s}'s employer?
N the company {s} works for
N the employer of {s}
N the company that employs {s}

@ p_spouse person person
F {s} is married to {o}.
Q who is {s} married to?
Q who is the spouse of {s}?
Q who is {s}'s spouse?
N the spouse of {s}
N the person {s} is married to
N {s}'s spouse

@ p_mentor person person
F The mentor of {s} is {o}.
F {s} was mentored by {o}.
Q who is the mentor of {s}?
Q who mentored {s}?
Q who is {s}'s mentor?
N the mentor of {s}
N the person who mentored {s}
N {s}'s mentor

@ p_sport person sport
F The favourite sport of {s} is {o}.
F {o} is the sport that {s} likes best.
Q what is the favourite sport of {s}?
Q which sport does {s} like best?
Q what is {s}'s favourite sport?
N the favourite sport of {s}
N the sport {s} likes best
N {s}'s favourite sport

@ p_instrument person instrument
Q which instrument is played by {s}?
F {s} plays {o}.
Q which instrument does {s} play?
Q what musical instrument does {s} play?
N the instrument {s} plays
N the instrument played by {s}

@ p_language person language
F {s} speaks {o} as a first language.
F The mother tongue of {s} is {o}.
Q what is the mother tongue of {s}?
Q what is the first language of {s}?
Q which language does {s} speak natively?
Q what is {s}'s native language?
N the mother tongue of {s}
N the first language of {s}
N the language {s} speaks natively

@ p_occupation person occupation
F {s} works as {o}.
Q what does {s} do for a living?
Q what is the occupation of {s}?
Q what is {s}'s job?

@ p_award person award
F {s} was awarded {o}.
F {o} was given to {s}.
Q which award did {s} receive?
Q what prize was {s} awarded?
Q which prize was given to {s}?
N the award {s} received
N the prize given to {s}
N the prize awarded to {s}

@ p_team person team
Q which team has the support of {s}?
F {s} is a supporter of {o}.
F {s} supports {o}.
Q which team does {s} support?
Q what sports team is {s} a supporter of?
Q which team is {s} a fan of?
N the team {s} supports
N the team supported by {s}

@ p_book person book
F {s}'s favourite book is {o}.
F The book {s} loves most is {o}.
Q what is the favourite book of {s}?
Q which book does {s} love most?
Q what is {s}'s favourite book?
N the favourite book of {s}
N the book {s} loves most
N {s}'s favourite book

@ p_film person film
F The film {s} likes best is {o}.
F {o} is the favourite film of {s}.
Q what is the favourite film of {s}?
Q which film does {s} like best?
Q what is {s}'s favourite film?
N the favourite film of {s}
N the film {s} likes best

@ p_dish person dish
F {o} is the favourite dish of {s}.
F {s} likes to eat {o} above all else.
Q what is the favourite dish of {s}?
Q which dish does {s} like to eat above all else?
Q what is {s}'s favourite dish?
N the favourite dish of {s}
N {s}'s favourite dish

@ p_car person company
Q which company made the car driven by {s}?
N the company that made the car driven by {s}
F {s} drives a car made by {o}.
Q which company made the car {s} drives?
Q who makes the car that {s} drives?
Q what make of car does {s} drive?
N the company that made the car {s} drives
N the maker of the car {s} drives

@ p_honorary person university
Q which university gave an honorary doctorate to {s}?
N the university that gave an honorary doctorate to {s}
F {s} holds an honorary doctorate from {o}.
F {o} gave an honorary doctorate to {s}.
Q which university gave {s} an honorary doctorate?
Q from which university does {s} hold an honorary doctorate?
N the university that gave {s} an honorary doctorate
N the university from which {s} holds an honorary doctorate

@ p_column person newspaper
Q which newspaper carries the weekly column of {s}?
F {s} writes a weekly column for {o}.
Q which newspaper does {s} write a column for?
Q for which newspaper does {s} write a weekly column?
Q what newspaper carries {s}'s weekly column?
N the newspaper {s} writes a column for
N the newspaper that carries the weekly column of {s}

@ p_airline person airline
Q which airline is the one most often flown by {s}?
N the airline most often flown by {s}
F {s} is a frequent flyer with {o}.
F The airline {s} flies with most often is {o}.
Q which airline does {s} fly with most often?
Q with which airline is {s} a frequent flyer?
Q what is {s}'s usual airline?
N the airline {s} flies with most often
N the airline with which {s} is a frequent flyer

@ p_band person band
F The favourite band of {s} is {o}.
Q what is the favourite band of {s}?
Q which band does {s} like most?
Q what is {s}'s favourite band?
N the favourite band of {s}
N the band {s} likes most

@ p_painting person painting
F The painting {s} admires most is {o}.
Q which painting does {s} admire most?
Q what painting is most admired by {s}?
N the painting {s} admires most
N the painting most admired by {s}

@ c_country city country
Q which country contains {s}?
N the country that contains {s}
F {s} is a city in {o}.
F The city of {s} belongs to {o}.
Q in which country is {s} located?
Q what country does {s} belong to?
N the country where {s} is located
N the country that {s} belongs to

@ c_mayor city person
F The mayor of {s} is {o}.
F {o} serves as mayor of {s}.
Q who is the mayor of {s}?
Q who serves as mayor of {s}?
Q who is {s}'s mayor?
N the mayor of {s}
N the person who serves as mayor of {s}

@ c_twin city city
F {s} is twinned with {o}.
F The twin city of {s} is {o}.
Q which city is {s} twinned with?
Q what is the twin city of {s}?
Q what is {s}'s twin city?
N the twin city of {s}
N the city that {s} is twinned with

@ c_river city river
N the river that flows past {s}
F {s} lies on the banks of {o}.
Q which river does {s} lie on?
Q on the banks of which river does {s} lie?
Q what river flows past {s}?
N the river {s} lies on
N the river on whose banks {s} lies

@ c_employer city company
F The largest employer in {s} is {o}.
Q which company is the largest employer in {s}?
Q what is the largest employer in {s}?
Q who employs the most people in {s}?
N the largest employer in {s}
N the company that is the largest employer in {s}

@ c_uni city university
F The oldest university in {s} is {o}.
Q what is the oldest university in {s}?
Q which university is the oldest in {s}?
N the oldest university in {s}

@ c_team city team
F The most popular sports team in {s} is {o}.
F {o} is the most popular team among the people of {s}.
Q what is the most popular sports team in {s}?
Q which team is the most popular in {s}?
N the most popular sports team in {s}
N the team that is most popular in {s}

@ c_museum city museum
F The most visited museum in {s} is {o}.
Q what is the most visited museum in {s}?
Q which museum gets the most visitors in {s}?
N the most visited museum in {s}
N the museum that gets the most visitors in {s}

@ c_founder city person
F The city of {s} was founded by {o}.
Q who founded {s}?
Q who was the founder of {s}?
Q by whom was {s} founded?
N the founder of {s}
N the person who founded {s}

@ c_paper city newspaper
F The leading daily newspaper in {s} is {o}.
Q what is the leading daily newspaper in {s}?
Q which newspaper is the leading daily in {s}?
N the leading daily newspaper in {s}

@ c_dish city dish
F The signature dish of {s} is {o}.
F {o} is the signature dish of {s}.
Q what is the signature dish of {s}?
Q which dish is {s} best known for?
Q what is {s}'s signature dish?
N the signature dish of {s}
N the dish {s} is best known for

@ c_airline city airline
F The busiest airline at the airport of {s} is {o}.
Q which airline is the busiest at the airport of {s}?
Q what is the busiest airline at the airport of {s}?
N the busiest airline at the airport of {s}

@ n_capital country city
F The capital of {s} is {o}.
F {o} is the capital city of {s}.
Q what is the capital of {s}?
Q which city is the capital of {s}?
Q which city serves as the capital of {s}?
Q what is {s}'s capital?
N the capital of {s}
N the capital city of {s}
N {s}'s capital

@ n_language country language
F The official language of {s} is {o}.
F {o} is the official language of {s}.
Q what is the official language of {s}?
Q which language is official in {s}?
Q what language is the official one in {s}?
N the official language of {s}

@ n_head country person
F {o} is the head of state of {s}.
F The head of state of {s} is {o}.
Q who is the head of state of {s}?
Q which person is the head of state of {s}?
Q who is {s}'s head of state?
N the head of state of {s}
N {s}'s head of state

@ n_currency country currency
F The currency used in {s} is {o}.
F {o} is the legal tender of {s}.
Q what currency is used in {s}?
Q which currency is legal tender in {s}?
Q what is the currency of {s}?

@ n_sport country sport
F The national sport of {s} is {o}.
Q what is the national sport of {s}?
Q which sport is the national sport of {s}?
Q what is {s}'s national sport?
N the national sport of {s}
N {s}'s national sport

@ n_largest country city
F The largest city in {s} is {o}.
F {o} is the largest city of {s}.
Q what is the largest city in {s}?
Q which city is the largest in {s}?
Q what is {s}'s largest city?
N the largest city in {s}
N {s}'s largest city

@ n_mountain country mountain
F {o} is the highest mountain in {s}.
F The highest peak of {s} is {o}.
Q what is the highest mountain in {s}?
Q which mountain is the highest peak of {s}?
Q what is {s}'s highest mountain?
N the highest mountain in {s}
N the highest peak of {s}

@ n_river country river
F The longest river in {s} is {o}.
Q what is the longest river in {s}?
Q which river is the longest in {s}?
N the longest river in {s}

@ n_carrier country airline
F The flag carrier of {s} is {o}.
F {o} is the national airline of {s}.
Q what is the flag carrier of {s}?
Q which airline is the national airline of {s}?
Q what is {s}'s national airline?
N the flag carrier of {s}
N the national airline of {s}

@ n_dish country dish
F The national dish of {s} is {o}.
Q what is the national dish of {s}?
Q which dish is the national dish of {s}?
Q what is {s}'s national dish?
N the national dish of {s}

@ n_poet country person
F The national poet of {s} is {o}.
F {o} is honoured as the national poet of {s}.
Q who is the national poet of {s}?
Q who is honoured as the national poet of {s}?
N the national poet of {s}

@ n_continent country continent
F {s} is a country in {o}.
Q on which continent is {s}?
Q which continent is {s} part of?

@ co_hq company city
F {s} is headquartered in {o}.
F The headquarters of {s} are in {o}.
Q where is {s} headquartered?
Q in which city is the headquarters of {s}?
Q which city hosts the headquarters of {s}?
Q where are {s}'s headquarters?
N the city where {s} is headquartered
N the city that hosts the headquarters of {s}

@ co_ceo company person
F The chief executive of {s} is {o}.
F {o} is the chief executive of {s}.
Q who is the chief executive of {s}?
Q who runs {s} as chief executive?
Q who is {s}'s chief executive?
N the chief executive of {s}
N {s}'s chief executive

@ co_founder company person
F {s} was founded by {o}.
F The founder of {s} is {o}.
Q who founded {s}?
Q who is the founder of {s}?
Q which person founded {s}?
N the founder of {s}
N the person who founded {s}

@ co_parent company company
F {s} is a subsidiary of {o}.
Q which company is {s} a subsidiary of?
Q what is the parent company of {s}?
Q which company owns {s}?
N the parent company of {s}
N the company that owns {s}

@ co_sponsor company team
Q which team is sponsored by {s}?
F {s} is the main sponsor of {o}.
Q which team does {s} sponsor?
Q which sports team has {s} as its main sponsor?
N the team sponsored by {s}
N the team whose main sponsor is {s}

@ co_rival company company
F The biggest competitor of {s} is {o}.
Q who is the biggest competitor of {s}?
Q which company is the biggest competitor of {s}?
Q what is {s}'s biggest competitor?
N the biggest competitor of {s}
N the company that is the biggest competitor of {s}

@ u_city university city
F {s} is located in {o}.
F The campus of {s} is in {o}.
Q where is {s} located?
Q in which city is {s}?
Q in which city is the campus of {s}?
N the city where {s} is located
N the city that is home to {s}

@ u_chancellor university person
F The chancellor of {s} is {o}.
Q who is the chancellor of {s}?
Q who serves as chancellor of {s}?
N the chancellor of {s}

@ u_founder university person
F {s} was established by {o}.
Q who established {s}?
Q by whom was {s} established?
N the person who established {s}

@ u_language university language
F Lectures at {s} are given in {o}.
Q in which language are lectures given at {s}?
Q what is the language of instruction at {s}?
N the language of instruction at {s}
N the language in which lectures are given at {s}

@ u_partner university university
Q which university is the exchange partner of {s}?
F {s} runs an exchange programme with {o}.
Q which university does {s} run an exchange programme with?
Q with which university does {s} have an exchange programme?
N the university that {s} runs an exchange programme with
N the exchange partner of {s}

@ b_author book person
F {s} was written by {o}.
F The author of {s} is {o}.
Q who wrote {s}?
Q who is the author of {s}?
Q which writer is behind {s}?
N the author of {s}
N the person who wrote {s}

@ b_language book language
F {s} was originally written in {o}.
Q in which language was {s} originally written?
Q what was the original language of {s}?
N the language in which {s} was originally written
N the original language of {s}

@ b_publisher book company
F {s} was first published by {o}.
Q which company first published {s}?
Q who was the first publisher of {s}?
N the company that first published {s}
N the first publisher of {s}

@ b_setting book city
Q which city is the setting of the story of {s}?
N the city that is the setting of the story of {s}
F The story of {s} is set in {o}.
Q in which city is the story of {s} set?
Q where is the story of {s} set?
N the city where the story of {s} is set

@ b_adaptation book film
F The screen adaptation of {s} is {o}.
Q what is the screen adaptation of {s}?
Q which film is the screen adaptation of {s}?
N the screen adaptation of {s}
N the film adapted from {s}

@ b_dedication book person
Q who received the dedication of {s}?
N the person who received the dedication of {s}
F {s} is dedicated to {o}.
Q to whom is {s} dedicated?
Q who is {s} dedicated to?
N the person to whom {s} is dedicated

@ f_director film person
F {s} was directed by {o}.
F The director of {s} is {o}.
Q who directed {s}?
Q who is the director of {s}?
Q which filmmaker directed {s}?
N the director of {s}
N the person who directed {s}

@ f_star film person
F The lead role in {s} is played by {o}.
F {o} plays the lead role in {s}.
Q who plays the lead role in {s}?
Q which actor has the lead role in {s}?
Q who is the star of {s}?
N the lead actor of {s}
N the person who plays the lead role in {s}

@ f_shot film country
N the country that served as the filming location of {s}
F {s} was filmed in {o}.
Q in which country was {s} filmed?
Q where was {s} filmed?
Q which country served as the filming location of {s}?
N the country where {s} was filmed

@ f_studio film company
F {s} was produced by {o}.
Q which company produced {s}?
Q what company was the producer of {s}?
N the company that produced {s}

@ f_composer film person
F The score of {s} was composed by {o}.
Q who composed the score of {s}?
Q who wrote the music for {s}?
N the composer of the score of {s}
N the person who composed the score of {s}

@ f_premiere film city
F {s} had its premiere in {o}.
Q in which city did {s} have its premiere?
Q where did {s} premiere?
Q which city hosted the premiere of {s}?
N the city where {s} had its premiere
N the city that hosted the premiere of {s}

@ f_source film book
Q which book is the basis of {s}?
N the book that is the basis of {s}
F The film {s} is based on the book {o}.
Q which book is {s} based on?
Q on which book is {s} based?
N the book that {s} is based on
N the book on which {s} is based

@ t_home team city
Q which city has the home ground of {s}?
N the city that has the home ground of {s}
F The home ground of {s} is in {o}.
Q in which city is the home ground of {s}?
Q where is the home ground of {s}?
N the city where the home ground of {s} is

@ t_coach team person
F The head coach of {s} is {o}.
F {o} is the head coach of {s}.
Q who is the head coach of {s}?
Q who coaches {s}?
Q which person is the head coach of {s}?
N the head coach of {s}

@ t_captain team person
F The captain of {s} is {o}.
Q who is the captain of {s}?
Q who captains {s}?
N the captain of {s}

@ t_owner team company
F The owner of {s} is {o}.
Q who is the owner of {s}?
Q which company is the owner of {s}?
Q which company owns {s}?
N the owner of {s}
N the company that owns {s}

@ t_sport team sport
F The sport played by {s} is {o}.
Q which sport is played by {s}?
Q what sport is {s} known for playing?
N the sport played by {s}

@ t_rival team team
F The fiercest rival of {s} is {o}.
Q who is the fiercest rival of {s}?
Q which team is the fiercest rival of {s}?
N the fiercest rival of {s}

@ bd_city band city
Q which city was the starting point of {s}?
N the city that was the starting point of {s}
F {s} started out in {o}.
Q in which city did {s} start out?
Q where did {s} start out?
N the city where {s} started out

@ bd_singer band person
F The lead singer of {s} is {o}.
Q who is the lead singer of {s}?
Q who sings lead for {s}?
Q who fronts {s}?
N the lead singer of {s}

@ bd_label band company
Q which company gave a recording contract to {s}?
N the company that gave a recording contract to {s}
F {s} signed a recording contract with {o}.
Q which company did {s} sign a recording contract with?
Q with which company did {s} sign a recording contract?
N the company {s} signed a recording contract with

@ bd_genre band genre
Q what is the genre of the music of {s}?
F The music of {s} is classified as {o}.
Q how is the music of {s} classified?
Q which genre is the music of {s} classified as?
Q what genre does the music of {s} belong to?
N the genre of the music of {s}
N the genre that the music of {s} is classified as

@ bd_manager band person
F The manager of {s} is {o}.
Q who is the manager of {s}?
Q who manages {s}?
N the manager of {s}

@ m_city museum city
Q which city is home to {s}?
N the city that is home to {s}
F {s} can be visited in {o}.
Q in which city can {s} be visited?
Q where can {s} be visited?
N the city where {s} can be visited

@ m_director museum person
F {s} is run by {o}.
Q who runs {s}?
Q by whom is {s} run?
N the person who runs {s}

@ m_exhibit museum painting
F The most famous work on display at {s} is {o}.
Q what is the most famous work on display at {s}?
Q which painting is the most famous work on display at {s}?
N the most famous work on display at {s}

@ pt_painter painting person
F {s} was painted by {o}.
Q who painted {s}?
Q which artist painted {s}?
N the person who painted {s}
N the painter of {s}

@ pt_museum painting museum
F {s} hangs in {o}.
Q in which museum does {s} hang?
Q where does {s} hang?
Q which museum holds {s}?
N the museum where {s} hangs
N the museum that holds {s}

@ pt_owner painting person
F The last private owner of {s} was {o}.
Q who was the last private owner of {s}?
Q which person last owned {s} privately?
N the last private owner of {s}

@ s_origin sport country
N the country of origin of {s}
F The sport of {s} originated in {o}.
Q in which country did {s} originate?
Q where did {s} originate?
Q which country is the birthplace of {s}?
N the country where {s} originated

@ s_body sport city
Q which city hosts the world governing body of {s}?
N the city that hosts the world governing body of {s}
F The world governing body of {s} is based in {o}.
Q in which city is the world governing body of {s} based?
Q where is the world governing body of {s} based?
N the city where the world governing body of {s} is based

@ s_champion sport person
F {o} is regarded as the greatest champion in the history of {s}.
Q who is regarded as the greatest champion in the history of {s}?
Q who is considered the greatest champion {s} has ever had?
N the person regarded as the greatest champion in the history of {s}

@ l_academy language city
Q which city hosts the academy that regulates {s}?
N the city that hosts the academy that regulates {s}
F The academy that regulates {s} is based in {o}.
Q in which city is the academy that regulates {s} based?
Q where is the academy that regulates {s} based?
N the city where the academy that regulates {s} is based

@ l_writer language person
F The most celebrated writer in {s} is {o}.
Q who is the most celebrated writer in {s}?
Q which writer is the most celebrated in {s}?
N the most celebrated writer in {s}

@ a_hub airline city
N the city that hosts the main hub of {s}
F {s} has its main hub in {o}.
F The main hub of {s} is in {o}.
Q where is the main hub of {s}?
Q in which city does {s} have its main hub?
Q which city is the main hub of {s}?
N the city where {s} has its main hub
N the city that is the main hub of {s}

@ a_boss airline person
F {s} is led by {o}.
Q who leads {s}?
Q by whom is {s} led?
Q who is in charge of {s}?
N the person who leads {s}

@ a_country airline country
Q what is the country of registration of {s}?
N the country of registration of {s}
F {s} is registered in {o}.
Q in which country is {s} registered?
Q which country is {s} registered in?
N the country where {s} is registered

@ np_city newspaper city
Q which city is the place of publication of {s}?
N the city of publication of {s}
F {s} is published in {o}.
Q in which city is {s} published?
Q where is {s} published?
N the city where {s} is published

@ np_editor newspaper person
F The editor-in-chief of {s} is {o}.
Q who is the editor-in-chief of {s}?
Q who edits {s}?
N the editor-in-chief of {s}

@ np_owner newspaper company
Q which company is the proprietor of {s}?
N the company that is the proprietor of {s}
F {s} belongs to {o}.
Q which company does {s} belong to?
Q to which company does {s} belong?
N the company {s} belongs to
N the company that {s} belongs to

@ np_language newspaper language
Q what is the language of the articles in {s}?
N the language of the articles in {s}
F The articles in {s} are written in {o}.
Q in which language are the articles in {s} written?
Q what language are the articles in {s} written in?
N the language in which the articles in {s} are written

@ mt_country mountain country
N the country that is home to {s}
F {s} is a mountain in {o}.
F {s} rises in {o}.
Q in which country does {s} rise?
Q which country is home to {s}?
N the country where {s} rises

@ mt_climber mountain person
F The first person to climb {s} was {o}.
Q who was the first person to climb {s}?
Q who first climbed {s}?
N the first person to climb {s}

@ r_source river country
N the country that has the source of {s}
F {s} has its source in {o}.
Q in which country does {s} have its source?
Q in which country is the source of {s}?
N the country where {s} has its source

@ r_mouth river city
F {s} reaches the sea near {o}.
Q near which city does {s} reach the sea?
Q close to which city does {s} reach the sea?
N the city near which {s} reaches the sea

@ d_city dish city
Q which city saw the first written recipe for {s}?
N the city that saw the first written recipe for {s}
F The recipe for {s} was first written down in {o}.
Q in which city was the recipe for {s} first written down?
Q where was the recipe for {s} first written down?
N the city where the recipe for {s} was first written down

@ d_person dish person
F {s} was made famous by {o}.
Q who made {s} famous?
Q by whom was {s} made famous?
N the person who made {s} famous

@ aw_city award city
Q which city hosts the yearly presentation of {s}?
N the city that hosts the yearly presentation of {s}
F {s} is presented each year in {o}.
Q in which city is {s} presented each year?
Q where is {s} presented each year?
N the city where {s} is presented each year

@ aw_creator award person
F {s} was created by {o}.
Q who created {s}?
Q by whom was {s} created?
N the person who created {s}
N the creator of {s}

@ aw_funder award company
F {s} is funded by {o}.
Q which company funds {s}?
Q by which company is {s} funded?
N the company that funds {s}

@ i_country instrument country
Q which country invented {s}?
N the country that invented {s}
F {s} was invented in {o}.
Q in which country was {s} invented?
Q where was {s} invented?
N the country where {s} was invented

@ i_virtuoso instrument person
F {o} is considered the finest player of {s} in history.
Q who is considered the finest player of {s} in history?
Q who is thought of as history's finest player of {s}?
N the person considered the finest player of {s} in history

@ g_city genre city
Q which city saw the first emergence of {s}?
N the city that saw the first emergence of {s}
F The genre known as {s} first emerged in {o}.
Q in which city did {s} first emerge?
Q where did {s} first emerge?
N the city where {s} first emerged

@ g_pioneer genre person
F The pioneer of {s} is {o}.
Q who is the pioneer of {s}?
Q who pioneered {s}?
N the pioneer of {s}
"""

LEADS = [
    "Think about {np}.",
    "Consider {np}.",
    "Take {np}.",
    "Start with {np}.",
    "I have a question about {np}.",
    "Let's look at {np}.",
]
PREFIXES = ["Remind me, ", "Quick question: ", "Tell me, ", "I keep forgetting: ",
            "One thing I need to check: "]


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------
def cap(s):
    return s[0].upper() + s[1:]


def fold(s):
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


def parse_entities():
    E, REF = {}, {}
    for t, block in ENT.items():
        items = []
        for raw in block.replace("\n", " ").split(";"):
            raw = " ".join(raw.split())
            if not raw:
                continue
            name = raw
            if raw.startswith("the "):
                name = raw[4:]
            elif t == "occupation":
                assert raw.startswith("a ") or raw.startswith("an "), raw
                name = raw.split(" ", 1)[1]
            key = (t, name)
            assert key not in REF, "duplicate entity %r" % (key,)
            REF[key] = raw
            items.append(key)
        E[t] = items
    return E, REF


class Rel(object):
    def __init__(self, rid, st, ot):
        self.id, self.st, self.ot = rid, st, ot
        self.F, self.Q, self.N = [], [], []


def parse_relations(E):
    rels = []
    for line in REL_SPEC.strip().split("\n"):
        line = line.strip()
        if not line:
            continue
        tag, rest = line.split(" ", 1)
        if tag == "@":
            rid, st, ot = rest.split()
            assert st in E and ot in E, line
            rels.append(Rel(rid, st, ot))
        else:
            getattr(rels[-1], tag).append(rest)
    seen_f = {}
    ids = {}
    for r in rels:
        assert r.id not in ids
        ids[r.id] = r
        assert r.F and r.Q, r.id
        for f in r.F:
            assert f.count("{s}") == 1 and f.count("{o}") == 1 and f.endswith("."), f
            assert f not in seen_f, "duplicate fact template " + f
            seen_f[f] = 1
        for q in r.Q:
            assert q.count("{s}") == 1 and "{o}" not in q and q.endswith("?"), q
        assert any(q.endswith("{s}?") for q in r.Q) or r.id in (
            "r_mouth", "d_person", "i_virtuoso"), r.id
        for n in r.N:
            assert n.count("{s}") == 1 and "{o}" not in n, n
    by_st = {}
    for r in rels:
        by_st.setdefault(r.st, []).append(r)
    for r in rels:
        if r.ot in by_st:
            assert any(n.endswith("{s}") for n in r.N) or r.id in (
                "r_mouth", "d_person", "i_virtuoso"), "no end-position noun phrase for " + r.id
    return rels, ids, by_st


def clash(a, b):
    a, b = a.lower(), b.lower()
    return a in b or b in a


def answers_of(e):
    name = e[1]
    out = [name] + list(ALIASES.get(name, []))
    f = fold(name)
    if f != name and f not in out:
        out.append(f)
    return out


# --------------------------------------------------------------------------
# Build
# --------------------------------------------------------------------------
def build():
    rng = random.Random(SEED)
    E, REF = parse_entities()
    RELS, RID, BY_ST = parse_relations(E)

    cur, tix, all_pairs = {}, {}, []
    for r in RELS:
        for s in E[r.st]:
            while True:
                o = rng.choice(E[r.ot])
                if o[1] != s[1]:
                    break
            p = (r.id, s)
            cur[p] = o
            tix[p] = rng.randrange(len(r.F))
            all_pairs.append(p)

    hist = {}

    def hv(p):
        return hist.get(p) or [cur[p]]

    def finals_from(node, rels, i):
        if i == len(rels):
            return [node]
        out = []
        for v in hv((rels[i].id, node)):
            out += finals_from(v, rels, i + 1)
        return out

    def outdated_of(start, rels):
        res = []

        def rec(node, i, stale):
            if i == len(rels):
                if stale and node[1] not in res:
                    res.append(node[1])
                return
            h = hv((rels[i].id, node))
            for j in range(len(h) - 1, -1, -1):
                rec(h[j], i + 1, stale or j < len(h) - 1)

        rec(start, 0, False)
        gold = start
        for r in rels:
            gold = cur[(r.id, gold)]
        return [x for x in res if x != gold[1]]

    def pick_olds(rels, nodes, pos, n):
        rel = rels[pos]
        gold = nodes[-1]
        gans = answers_of(gold)
        names = [x[1] for x in nodes]
        olds = []
        for _ in range(300):
            if len(olds) == n:
                break
            v = rng.choice(E[rel.ot])
            if v in olds or v[1] in names:
                continue
            ok = True
            for f in finals_from(v, rels, pos + 1):
                if f[1] in names or any(clash(a, f[1]) for a in gans):
                    ok = False
                    break
            if ok:
                olds.append(v)
        return olds if len(olds) == n else None

    # kind of a subject string: 0 = a plain name or "that <type>", 1 = a light noun phrase
    # (one relation over a plain name, with the name at the end or as a possessive),
    # 2 = a heavy noun phrase (ends in a clause, or is nested twice). Possessive templates
    # take kind 0 only; a heavy phrase may only stand at the very end of a template.
    def np_of(rel, s, kind):
        c = [t for t in rel.N
             if (kind == 0 or "{s}'s" not in t) and (kind < 2 or t.endswith("{s}"))]
        if not c:
            return None, 0
        t = rng.choice(c)
        light = kind == 0 and (t.endswith("{s}") or t.startswith("{s}'s"))
        return t.format(s=s), (1 if light else 2)

    def ask(rel, s, kind):
        c = [t for t in rel.Q
             if (kind == 0 or "{s}'s" not in t) and (kind < 2 or t.endswith("{s}?"))]
        if not c:
            return None
        return rng.choice(c).format(s=s)

    def multi_question(start, rels):
        x = REF[start]
        n1, k1 = np_of(rels[0], x, 0)
        that1 = "that " + NOUN[rels[0].ot]
        if len(rels) == 2:
            if rng.random() < 0.62:
                body = ask(rels[1], n1, k1)
                if body is None:
                    return None
                if rng.random() < 0.12:
                    body = rng.choice(PREFIXES) + body
                return cap(body)
            return rng.choice(LEADS).format(np=n1) + " " + cap(ask(rels[1], that1, 0))
        r2, r3 = rels[1], rels[2]
        u = rng.random()
        if u < 0.42:
            n2, k2 = np_of(r2, n1, k1)
            body = ask(r3, n2, k2) if n2 else None
            if body is None:
                return None
            if rng.random() < 0.12:
                body = rng.choice(PREFIXES) + body
            return cap(body)
        if u < 0.74:
            n2, k2 = np_of(r2, that1, 0)
            body = ask(r3, n2, k2)
            if body is None:
                return None
            return rng.choice(LEADS).format(np=n1) + " " + cap(body)
        n2, k2 = np_of(r2, n1, k1)
        if n2 is None:
            return None
        return (rng.choice(LEADS).format(np=n2) + " "
                + cap(ask(r3, "that " + NOUN[r2.ot], 0)))

    twice_flags = [True] * N_TWICE + [False] * (N_UPDATED - N_TWICE)
    rng.shuffle(twice_flags)
    used_gold = {}
    used_sig = {}
    first_use, last_use = {}, {}
    questions_seen = {}
    multi = []
    updated_order = []
    secondary_left = [N_SECONDARY]

    startable = [r for r in RELS if r.ot in BY_ST]

    def try_chain(hops, pos):
        r1 = rng.choice(startable)
        rels = [r1]
        for i in range(1, hops):
            c = [r for r in BY_ST[rels[-1].ot] if i == hops - 1 or r.ot in BY_ST]
            if not c:
                return False
            rels.append(rng.choice(c))
        sig = tuple(r.id for r in rels)
        if sig in used_sig or first_use.get(r1.id, 0) >= 3 or last_use.get(rels[-1].id, 0) >= 3:
            return False
        start = rng.choice(E[r1.st])
        nodes, pairs = [start], []
        for r in rels:
            p = (r.id, nodes[-1])
            pairs.append(p)
            nodes.append(cur[p])
        if len(set(n[1] for n in nodes)) != hops + 1:
            return False
        if any(p in hist for p in pairs) or pairs[pos] in used_gold:
            return False
        if not twice_flags:
            return False
        positions = [pos]
        if secondary_left[0] > 0 and rng.random() < 0.15:
            others = [i for i in range(hops) if i != pos and pairs[i] not in used_gold]
            if others and len(twice_flags) >= 2:
                positions.append(rng.choice(others))
        added = []
        for k, ps in enumerate(positions):
            n_old = 2 if twice_flags[-1 - k] else 1
            olds = pick_olds(rels, nodes, ps, n_old)
            if olds is None:
                for p in added:
                    del hist[p]
                return False
            hist[pairs[ps]] = olds + [cur[pairs[ps]]]
            added.append(pairs[ps])
        gold = nodes[-1]
        ans = answers_of(gold)
        outd = outdated_of(start, rels)
        q = None
        if outd and not any(clash(a, o) for a in ans for o in outd):
            for _ in range(12):
                cand = multi_question(start, rels)
                if cand is None or cand in questions_seen:
                    continue
                low = cand.lower()
                if any(a.lower() in low for a in ans):
                    continue
                if any(n[1].lower() in low for n in nodes[1:]):
                    continue
                q = cand
                break
        if q is None:
            for p in added:
                del hist[p]
            return False
        for _ in added:
            twice_flags.pop()
        if len(added) == 2:
            secondary_left[0] -= 1
        updated_order.extend(added)
        for p in pairs:
            used_gold[p] = 1
        used_sig[sig] = 1
        first_use[r1.id] = first_use.get(r1.id, 0) + 1
        last_use[rels[-1].id] = last_use.get(rels[-1].id, 0) + 1
        questions_seen[q] = 1
        multi.append({"q": q, "start": start, "rels": [r.id for r in rels], "pos": pos,
                      "hops": hops})
        return True

    plan = [(2, 0)] * (N_TWO // 2) + [(2, 1)] * (N_TWO - N_TWO // 2)
    plan += [(3, 0)] * 6 + [(3, 1)] * (N_THREE - 12) + [(3, 2)] * 6
    rng.shuffle(plan)
    for hops, pos in plan:
        for _ in range(5000):
            if try_chain(hops, pos):
                break
        else:
            raise RuntimeError("could not build a chain")

    # single-hop questions
    single = []
    n_own = len(twice_flags)
    n_reuse = N_SINGLE - n_own
    assert 0 <= n_reuse <= len(updated_order)
    single_pairs = []
    rel_use = {}
    while len(single_pairs) < n_own:
        r = rng.choice(RELS)
        if rel_use.get(r.id, 0) >= 2:
            continue
        s = rng.choice(E[r.st])
        p = (r.id, s)
        if p in hist or p in used_gold:
            continue
        nodes = [s, cur[p]]
        olds = pick_olds([r], nodes, 0, 2 if twice_flags[-1] else 1)
        if olds is None:
            continue
        hist[p] = olds + [cur[p]]
        twice_flags.pop()
        used_gold[p] = 1
        rel_use[r.id] = rel_use.get(r.id, 0) + 1
        single_pairs.append(p)
        updated_order.append(p)
    reuse_pool = updated_order[:len(updated_order) - n_own]
    single_pairs += rng.sample(reuse_pool, n_reuse)
    rng.shuffle(single_pairs)
    for p in single_pairs:
        r, s = RID[p[0]], p[1]
        ans = answers_of(cur[p])
        for _ in range(50):
            body = ask(r, REF[s], 0)
            if rng.random() < 0.25:
                body = rng.choice(PREFIXES) + body
            q = cap(body)
            if q in questions_seen or any(a.lower() in q.lower() for a in ans):
                continue
            break
        else:
            raise RuntimeError("no single-hop wording")
        questions_seen[q] = 1
        single.append({"q": q, "start": s, "rels": [r.id], "hops": 1})
    rng.shuffle(multi)

    # which pairs are stated
    included = {}

    def close(node, rels, i):
        if i == len(rels):
            return
        p = (rels[i], node)
        included[p] = 1
        for v in hv(p):
            close(v, rels, i + 1)

    for m in multi + single:
        close(m["start"], m["rels"], 0)
    for m in multi + single:
        node = m["start"]
        ents = [node]
        for rid in m["rels"][:-1]:
            node = cur[(rid, node)]
            ents.append(node)
        for e in ents:
            for r in BY_ST.get(e[0], []):
                if rng.random() < 0.6:
                    included[(r.id, e)] = 1
    lines = sum(len(hv(p)) for p in included)
    rest = [p for p in all_pairs if p not in included]
    rng.shuffle(rest)
    assert lines <= N_FACTS
    for p in rest[:N_FACTS - lines]:
        included[p] = 1

    # order
    entries = []
    seq = 0
    for p in included:
        h = hv(p)
        if len(h) == 1:
            keys = [rng.random() * N_FACTS]
        else:
            hi = 4500.0 if len(h) == 2 else 2400.0
            gaps = [math.exp(rng.uniform(math.log(3.0), math.log(hi))) for _ in h[1:]]
            k = rng.uniform(0, N_FACTS - sum(gaps))
            keys = [k]
            for g in gaps:
                keys.append(keys[-1] + g)
        for k, v in zip(keys, h):
            entries.append((k, seq, p, v))
            seq += 1
    entries.sort(key=lambda e: (e[0], e[1]))
    facts = []
    for i, (_, _, p, v) in enumerate(entries):
        r = RID[p[0]]
        facts.append("%d. %s" % (i, cap(r.F[tix[p]].format(s=REF[p[1]], o=REF[v]))))

    def finish(m):
        rels = [RID[x] for x in m["rels"]]
        gold = m["start"]
        for r in rels:
            gold = cur[(r.id, gold)]
        d = {"q": m["q"], "answers": answers_of(gold), "outdated": outdated_of(m["start"], rels)}
        if m["hops"] > 1:
            d["hops"] = m["hops"]
        return d

    data = {"facts": facts,
            "single_hop": [finish(m) for m in single],
            "multi_hop": [finish(m) for m in multi]}
    meta = {"single": single, "multi": multi, "E": E, "REF": REF, "RELS": RELS, "RID": RID}
    return data, meta


# --------------------------------------------------------------------------
# Validation: works from the fact texts alone (plus the chain specification
# of each question), so it can be run on the re-read file.
# --------------------------------------------------------------------------
def validate(data, meta):
    E, REF, RELS, RID = meta["E"], meta["REF"], meta["RELS"], meta["RID"]
    look = {}
    for t in E:
        d = {}
        for k in E[t]:
            d[REF[k]] = k
            d[cap(REF[k])] = k
        look[t] = d
    tpls = []
    for r in RELS:
        for ti, f in enumerate(r.F):
            i_s, i_o = f.index("{s}"), f.index("{o}")
            a, b = ("s", "o") if i_s < i_o else ("o", "s")
            i1, i2 = min(i_s, i_o), max(i_s, i_o)
            tpls.append((r, ti, f[:i1], a, f[i1 + 3:i2], b, f[i2 + 3:]))

    facts = data["facts"]
    assert 5800 <= len(facts) <= 6200, "fact count"
    texts = {}
    newest, versions, tused = {}, {}, {}
    for i, line in enumerate(facts):
        head, text = line.split(". ", 1)
        assert head == str(i), "serial not consecutive at %d" % i
        assert text not in texts, "duplicate fact text: " + text
        texts[text] = i
        hits = []
        for (r, ti, pre, a, mid, b, post) in tpls:
            if not (text.startswith(pre) and text.endswith(post)):
                continue
            inner = text[len(pre):len(text) - len(post)]
            j = inner.find(mid)
            while j != -1:
                A, B = inner[:j], inner[j + len(mid):]
                ta = r.st if a == "s" else r.ot
                tb = r.st if b == "s" else r.ot
                ka, kb = look[ta].get(A), look[tb].get(B)
                if ka is not None and kb is not None:
                    if pre == "" or A == REF[ka]:
                        if B == REF[kb]:
                            s, o = (ka, kb) if a == "s" else (kb, ka)
                            hits.append((r.id, ti, s, o))
                j = inner.find(mid, j + 1)
        assert len(hits) == 1, "fact %d parses %d ways: %s" % (i, len(hits), text)
        rid, ti, s, o = hits[0]
        p = (rid, s)
        assert tused.setdefault(p, ti) == ti, "template changed within a pair"
        vs = versions.setdefault(p, [])
        assert o not in vs, "value repeated within a pair"
        vs.append(o)
        newest[p] = o  # larger serial overrides
    n_upd = sum(1 for p in versions if len(versions[p]) > 1)
    n_twice = sum(1 for p in versions if len(versions[p]) == 3)
    assert all(len(v) <= 3 for v in versions.values())
    assert 150 <= n_upd <= 170, "updated pairs %d" % n_upd
    assert 25 <= n_twice <= 35, "twice-updated pairs %d" % n_twice

    lows = [t.lower() for t in texts]
    lows_np = [t[:-1] for t in lows]
    seen_q = {}
    stats = {"pos": {}, "stale_diff": 0, "multi_upd_chains": 0}

    def check(d, m):
        q = d["q"]
        assert q not in seen_q, "duplicate question"
        seen_q[q] = 1
        ql = q.lower()
        for t in lows_np:
            assert t not in ql, "question contains a fact sentence"
        node = m["start"]
        nodes = [node]
        n_updated_hops = 0
        for rid in m["rels"]:
            p = (rid, node)
            assert p in newest, "missing hop fact"
            if len(versions[p]) > 1:
                n_updated_hops += 1
            node = newest[p]
            nodes.append(node)
        assert len(set(n[1] for n in nodes)) == len(nodes), "entity visited twice"
        assert n_updated_hops >= 1, "no updated hop"
        gold = nodes[-1]
        assert d["answers"][0] == gold[1], "gold mismatch"
        assert d["answers"] == answers_of(gold)
        res = []
        stale_diff = [False]

        def rec(n, i, stale, mid_stale):
            if i == len(m["rels"]):
                if stale and n[1] not in res:
                    res.append(n[1])
                if mid_stale and n[1] != gold[1]:
                    stale_diff[0] = True
                return
            p = (m["rels"][i], n)
            assert p in versions, "missing fact on a stale path"
            h = versions[p]
            for j in range(len(h) - 1, -1, -1):
                old = j < len(h) - 1
                rec(h[j], i + 1, stale or old,
                    mid_stale or (old and i < len(m["rels"]) - 1))

        rec(m["start"], 0, False, False)
        outd = [x for x in res if x != gold[1]]
        assert outd, "empty outdated"
        assert d["outdated"] == outd, "outdated mismatch"
        for a in d["answers"]:
            assert a.lower() not in ql, "gold in question"
            for o in outd:
                assert not clash(a, o), "gold/outdated overlap"
        for n in nodes[1:-1]:
            assert n[1].lower() not in ql, "intermediate entity named in question"
        return n_updated_hops, stale_diff[0]

    assert len(data["single_hop"]) == N_SINGLE and len(meta["single"]) == N_SINGLE
    for d, m in zip(data["single_hop"], meta["single"]):
        assert "hops" not in d and len(m["rels"]) == 1
        check(d, m)
    assert len(data["multi_hop"]) == N_TWO + N_THREE
    hops = {2: 0, 3: 0}
    for d, m in zip(data["multi_hop"], meta["multi"]):
        assert d["hops"] == len(m["rels"]) == m["hops"]
        hops[d["hops"]] += 1
        nu, sd = check(d, m)
        node = m["start"]
        for rid in m["rels"][:m["pos"]]:
            node = newest[(rid, node)]
        assert len(versions[(m["rels"][m["pos"]], node)]) > 1, "designated hop not updated"
        name = "first" if m["pos"] == 0 else ("last" if m["pos"] == d["hops"] - 1 else "middle")
        stats["pos"][name] = stats["pos"].get(name, 0) + 1
        stats["stale_diff"] += 1 if sd else 0
        stats["multi_upd_chains"] += 1 if nu > 1 else 0
    assert hops == {2: N_TWO, 3: N_THREE}, hops

    stats.update({"facts": len(facts), "updated": n_upd, "twice": n_twice,
                  "pairs": len(versions), "two": hops[2], "three": hops[3]})
    return stats, versions


def write_readme(stats, gaps, meta):
    n_rel = len(meta["RELS"])
    n_types = len(meta["E"])
    n_ent = sum(len(v) for v in meta["E"].values())
    n_ftpl = sum(len(r.F) for r in meta["RELS"])
    n_qtpl = sum(len(r.Q) for r in meta["RELS"])
    n_ntpl = sum(len(r.N) for r in meta["RELS"])
    pos = stats["pos"]
    txt = """# set6: held-out FactConsolidation-style set

Written blind on 2026-12-12 as a fresh test set in the style of the FactConsolidation task of
MemoryAgentBench (Hu et al., arXiv 2507.05257). The author of this set did not look at any other
file of the repository, at the earlier sets, or at the system that is tested on it, and did not
download the original benchmark data. Do not tune on this set.

## How it was made

`generate6.py` (Python 3, standard library only, fixed seed %(seed)d) holds everything:

- hand-written tables of %(n_ent)d real, well-known entities of %(n_types)d types;
- %(n_rel)d relations between those types, with %(n_ftpl)d fact sentence templates, %(n_qtpl)d question
  templates and %(n_ntpl)d noun-phrase templates (used to nest one relation inside another question);
- a random "world": every subject+relation pair gets a randomly drawn value, so facts are
  counterfactual and an answer can only come from the list;
- one fact template is fixed per subject+relation pair, so an update restates the same sentence
  with a new value; the fact with the larger serial number is the current one;
- multi-hop chains are drawn first, each with one designated updated hop (some chains have a
  second updated hop); every stale value of an intermediate hop has its own next-hop fact in the
  list and leads to a different final answer;
- single-hop questions ask for the current value of an updated pair (some of these pairs are
  also hops of multi-hop chains);
- the rest of the list is filled with other relations of the same subjects and the same
  relations for other subjects; the tables contain confusable names on purpose (people and
  places sharing a name, books and films with the same title, similar company names, and so on);
- questions are built from their own question templates (direct, nested, and two-sentence
  forms), never from a fact sentence; a multi-hop question names only the starting entity.

Rebuild (byte for byte) with `python3 -I generate6.py`.

## Counts

| item | count |
|---|---|
| facts | %(facts)d |
| distinct subject+relation pairs | %(pairs)d |
| updated pairs | %(updated)d |
| pairs updated twice | %(twice)d |
| single-hop questions | %(single)d |
| multi-hop questions, 2 hops | %(two)d |
| multi-hop questions, 3 hops | %(three)d |
| designated updated hop: first / middle / last | %(first)d / %(middle)d / %(last)d |
| chains with more than one updated hop | %(multi_upd)d |
| chains where a stale intermediate value leads to a different answer | %(stale)d |
| relations | %(n_rel)d |
| entity types | %(n_types)d |
| serial gap between a fact and its update: min / median / max | %(gmin)d / %(gmed)d / %(gmax)d |

A two-hop chain has no middle hop, so "middle" can only come from the three-hop chains; most
three-hop chains therefore have their designated update in the middle.

## Schema (set6.json)

```json
{
  "facts": ["0. <sentence>", "1. <sentence>", "..."],
  "single_hop": [{"q": "<question>", "answers": ["<gold>", "<alias>"], "outdated": ["<older value>"]}],
  "multi_hop":  [{"q": "<question>", "answers": ["<gold>"], "outdated": ["<stale answer>"], "hops": 2}]
}
```

- `answers`: the gold value first, then only obvious aliases (including a spelling without
  diacritics where the name has them).
- `outdated`: every final value that is reached when an outdated value is followed at any hop,
  minus the gold. Never empty.

## Validation

The generator validates the built set before writing, then re-reads the written file and
validates it again. The checks work from the fact texts (each sentence is parsed back into
relation, subject and value):

- fact count in range; serials start at 0 and are consecutive; fact texts unique;
- every fact sentence parses in exactly one way; one template per subject+relation pair;
  no value repeated within a pair;
- the newest value of each pair is re-derived from serial order;
- updated-pair and twice-updated-pair counts in range;
- 60 single-hop, 80 two-hop and 40 three-hop questions; no duplicate questions;
- every hop's fact exists (also on every stale path); chains resolve through the newest values;
  the gold is the first answer; no entity is visited twice in a chain;
- at least one hop of each chain is an updated pair, and the designated hop is updated;
- `outdated` is recomputed and compared, is never empty, and never overlaps the gold or its
  aliases (no string containment either way);
- gold and aliases never appear in their own question; intermediate entities never appear in a
  multi-hop question;
- no question equals or contains a fact sentence;
- the re-read file equals the built data.
""" % {
        "seed": SEED, "n_ent": n_ent, "n_types": n_types, "n_rel": n_rel, "n_ftpl": n_ftpl,
        "n_qtpl": n_qtpl, "n_ntpl": n_ntpl, "facts": stats["facts"], "pairs": stats["pairs"],
        "updated": stats["updated"], "twice": stats["twice"], "single": N_SINGLE,
        "two": stats["two"], "three": stats["three"], "first": pos.get("first", 0),
        "middle": pos.get("middle", 0), "last": pos.get("last", 0),
        "multi_upd": stats["multi_upd_chains"], "stale": stats["stale_diff"],
        "gmin": gaps[0], "gmed": gaps[1], "gmax": gaps[2],
    }
    with open(os.path.join(HERE, "README6.md"), "w", encoding="utf-8") as fh:
        fh.write(txt)


def main():
    data, meta = build()
    stats, versions = validate(data, meta)
    out = json.dumps(data, ensure_ascii=False, indent=1) + "\n"
    path = os.path.join(HERE, "set6.json")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(out)
    with open(path, "r", encoding="utf-8") as fh:
        again = json.loads(fh.read())
    assert again == data, "re-read file differs"
    stats2, _ = validate(again, meta)
    assert stats2 == stats
    gaps = compute_gaps(again, meta)
    write_readme(stats, gaps, meta)
    print("validation passed")
    for k in sorted(stats):
        print(k, stats[k])
    print("relations", len(meta["RELS"]), "types", len(meta["E"]),
          "entities", sum(len(v) for v in meta["E"].values()))
    print("gaps min/median/max", gaps)


def compute_gaps(data, meta):
    """Serial distance between successive statements of the same pair (sentence minus value)."""
    # Every updated pair is asked about or sits on a question's path, so walk the questions.
    REF = meta["REF"]
    by_text = {}
    for line in data["facts"]:
        head, text = line.split(". ", 1)
        by_text[text] = int(head)
    RID = meta["RID"]
    done = {}
    gaps = []

    def serials(rid, s):
        r = RID[rid]
        found = []
        for f in r.F:
            for o in meta["E"][r.ot]:
                t = cap(f.format(s=REF[s], o=REF[o]))
                if t in by_text:
                    found.append((by_text[t], o))
        found.sort()
        return found

    def walk(node, rels, i):
        if i == len(rels):
            return
        p = (rels[i], node)
        fs = serials(rels[i], node)
        if p not in done:
            done[p] = 1
            for a, b in zip(fs, fs[1:]):
                gaps.append(b[0] - a[0])
        for _, o in fs:
            walk(o, rels, i + 1)

    for m in meta["single"] + meta["multi"]:
        walk(m["start"], m["rels"], 0)
    gaps.sort()
    return (gaps[0], gaps[len(gaps) // 2], gaps[-1])


if __name__ == "__main__":
    main()
