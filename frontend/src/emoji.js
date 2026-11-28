const RULES = [
  [/salad/i, "🥗"], [/buddha/i, "🥗"], [/biryani|rice and curry|green thai/i, "🍛"], [/butter chicken/i, "🍛"],
  [/paneer/i, "🍢"], [/chana|dal |lentil|minestrone|tom yum/i, "🍲"], [/kottu/i, "🥘"], [/pol sambol/i, "🫓"],
  [/fish|salmon/i, "🐟"], [/hopper/i, "🥞"], [/carbonara|spaghetti/i, "🍝"], [/pizza/i, "🍕"], [/risotto/i, "🍚"],
  [/sushi/i, "🍣"], [/teriyaki/i, "🍱"], [/ramen|pad thai/i, "🍜"], [/miso/i, "🥣"], [/burger/i, "🍔"],
  [/oatmeal/i, "🥣"], [/yogurt/i, "🥛"], [/falafel/i, "🧆"], [/shawarma|burrito/i, "🌯"], [/hummus/i, "🫓"],
  [/tofu/i, "🥢"], [/egg fried/i, "🍳"], [/sweet and sour/i, "🍗"], [/taco/i, "🌮"], [/guacamole/i, "🥑"],
];
export const emojiFor = (name) => (RULES.find(([re]) => re.test(name)) || [null, "🍽️"])[1];

const TINTS = {
  "indian": "#D6E6FF", "sri-lankan": "#E3EEFF", "italian": "#C9E0FF", "japanese": "#DDEBFF", "american": "#BFDBFF", "western": "#D6E6FF", "middle-eastern": "#E3EEFF", "thai": "#C9E0FF", "chinese": "#DDEBFF", "mexican": "#BFDBFF",
};
export const tintFor = (cuisine) => TINTS[cuisine] || "#E3EEFF";
