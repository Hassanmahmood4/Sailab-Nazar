/**
 * Districts of Pakistan with headquarters coordinates, the channel that
 * governs their flood behaviour, and a baseline exposure weight (0–1)
 * derived from floodplain position. Exposure feeds the local fallback
 * estimate only; the service uses each district's satellite flood record.
 *
 * Tuple: [name, lat, lng, river, exposure]
 */

export type District = {
  name: string;
  lat: number;
  lng: number;
  river: string;
  exposure: number;
  province: ProvinceId;
};

export type ProvinceId =
  | "punjab"
  | "sindh"
  | "kp"
  | "balochistan"
  | "ajk"
  | "gb"
  | "ict";

type Row = [string, number, number, string, number];

const RAW: Record<ProvinceId, { label: string; districts: Row[] }> = {
  punjab: {
    label: "Punjab",
    districts: [
      ["Rajanpur", 29.104, 70.33, "Indus", 0.92],
      ["Dera Ghazi Khan", 30.046, 70.64, "Indus", 0.88],
      ["Muzaffargarh", 30.073, 71.193, "Chenab and Indus", 0.9],
      ["Layyah", 30.961, 70.939, "Indus", 0.82],
      ["Bhakkar", 31.633, 71.066, "Indus", 0.78],
      ["Mianwali", 32.585, 71.543, "Indus", 0.72],
      ["Jhang", 31.269, 72.316, "Chenab and Jhelum", 0.8],
      ["Multan", 30.196, 71.469, "Chenab", 0.7],
      ["Bahawalpur", 29.398, 71.683, "Sutlej", 0.66],
      ["Rahim Yar Khan", 28.42, 70.303, "Indus", 0.74],
      ["Narowal", 32.101, 74.873, "Ravi", 0.68],
      ["Sialkot", 32.492, 74.531, "Chenab", 0.64],
      ["Kasur", 31.118, 74.451, "Sutlej", 0.62],
      ["Chiniot", 31.72, 72.978, "Chenab", 0.6],
      ["Sargodha", 32.083, 72.671, "Jhelum", 0.55],
      ["Lahore", 31.549, 74.343, "Ravi", 0.52],
      ["Faisalabad", 31.418, 73.079, "Chenab", 0.38],
      ["Rawalpindi", 33.598, 73.044, "Soan", 0.34],
    ],
  },
  sindh: {
    label: "Sindh",
    districts: [
      ["Dadu", 26.732, 67.777, "Indus and Manchar", 0.95],
      ["Qambar Shahdadkot", 27.523, 67.982, "Indus", 0.92],
      ["Jacobabad", 28.282, 68.438, "Indus", 0.9],
      ["Kashmore", 28.434, 69.583, "Indus", 0.89],
      ["Shikarpur", 27.958, 68.638, "Indus", 0.86],
      ["Larkana", 27.558, 68.214, "Indus", 0.85],
      ["Khairpur", 27.529, 68.759, "Indus", 0.8],
      ["Sukkur", 27.705, 68.858, "Indus", 0.78],
      ["Shaheed Benazirabad", 26.244, 68.41, "Indus", 0.76],
      ["Badin", 24.656, 68.837, "Left Bank Outfall Drain", 0.84],
      ["Thatta", 24.747, 67.924, "Indus delta", 0.82],
      ["Sanghar", 26.046, 68.948, "Nara canal", 0.7],
      ["Mirpur Khas", 25.527, 69.012, "Nara canal", 0.68],
      ["Hyderabad", 25.396, 68.377, "Indus", 0.66],
      ["Tharparkar", 24.734, 69.804, "Seasonal nullahs", 0.55],
      ["Karachi", 24.861, 67.01, "Malir and Lyari", 0.48],
    ],
  },
  kp: {
    label: "Khyber Pakhtunkhwa",
    districts: [
      ["Nowshera", 34.016, 71.981, "Kabul", 0.9],
      ["Charsadda", 34.148, 71.741, "Swat and Kabul", 0.88],
      ["Swat", 34.777, 72.36, "Swat", 0.86],
      ["Dera Ismail Khan", 31.831, 70.902, "Indus", 0.84],
      ["Kohistan", 35.284, 73.101, "Indus", 0.82],
      ["Shangla", 34.851, 72.651, "Hill torrents", 0.8],
      ["Dir Lower", 34.833, 71.844, "Panjkora", 0.78],
      ["Tank", 32.216, 70.383, "Gomal", 0.74],
      ["Chitral", 35.852, 71.786, "Chitral", 0.72],
      ["Peshawar", 34.008, 71.578, "Kabul", 0.62],
      ["Mardan", 34.198, 72.045, "Kalpani", 0.6],
      ["Mansehra", 34.333, 73.2, "Siran and Kunhar", 0.66],
      ["Bannu", 32.986, 70.604, "Kurram", 0.58],
      ["Abbottabad", 34.149, 73.216, "Dor", 0.44],
      ["Karak", 33.117, 71.094, "Seasonal nullahs", 0.36],
    ],
  },
  balochistan: {
    label: "Balochistan",
    districts: [
      ["Sohbatpur", 28.512, 68.548, "Indus spill", 0.94],
      ["Jaffarabad", 28.302, 68.302, "Indus spill", 0.92],
      ["Naseerabad", 28.549, 68.048, "Nari and Bolan", 0.9],
      ["Kachhi", 29.472, 67.646, "Bolan", 0.84],
      ["Sibi", 29.545, 67.877, "Nari", 0.8],
      ["Lasbela", 25.802, 66.621, "Porali and Hub", 0.78],
      ["Khuzdar", 27.812, 66.612, "Mula", 0.66],
      ["Awaran", 26.457, 65.231, "Hill torrents", 0.62],
      ["Kech", 26.005, 63.048, "Kech Kaur", 0.6],
      ["Zhob", 31.341, 69.449, "Zhob", 0.56],
      ["Loralai", 30.372, 68.599, "Anambar", 0.54],
      ["Nushki", 29.549, 66.023, "Seasonal nullahs", 0.4],
      ["Gwadar", 25.126, 62.325, "Coastal", 0.44],
      ["Quetta", 30.183, 66.997, "Urban nullahs", 0.36],
    ],
  },
  ajk: {
    label: "Azad Jammu and Kashmir",
    districts: [
      ["Neelum", 34.583, 73.905, "Neelum", 0.82],
      ["Muzaffarabad", 34.37, 73.471, "Jhelum and Neelum", 0.78],
      ["Bagh", 33.979, 73.771, "Mahl", 0.66],
      ["Kotli", 33.518, 73.902, "Poonch", 0.62],
      ["Mirpur", 33.148, 73.751, "Jhelum and Mangla", 0.54],
    ],
  },
  gb: {
    label: "Gilgit Baltistan",
    districts: [
      ["Diamer", 35.421, 74.096, "Indus", 0.82],
      ["Hunza", 36.316, 74.652, "Hunza, glacial lakes", 0.8],
      ["Ghizer", 36.171, 73.762, "Ghizer, glacial lakes", 0.76],
      ["Gilgit", 35.918, 74.309, "Gilgit and Indus", 0.7],
      ["Astore", 35.365, 74.858, "Astore", 0.64],
      ["Skardu", 35.298, 75.633, "Indus", 0.6],
      ["Ghanche", 35.15, 76.334, "Shyok, glacial lakes", 0.58],
    ],
  },
  ict: {
    label: "Islamabad Capital Territory",
    districts: [["Islamabad", 33.684, 73.048, "Korang and Nullah Lai", 0.48]],
  },
};

export const PROVINCES = (Object.keys(RAW) as ProvinceId[]).map((id) => ({
  id,
  label: RAW[id].label,
}));

export const DISTRICTS: District[] = (Object.keys(RAW) as ProvinceId[]).flatMap(
  (province) =>
    RAW[province].districts.map(([name, lat, lng, river, exposure]) => ({
      name,
      lat,
      lng,
      river,
      exposure,
      province,
    })),
);

export function districtsIn(province: ProvinceId | ""): District[] {
  if (!province) return [];
  return DISTRICTS.filter((d) => d.province === province);
}

export function findDistrict(
  province: ProvinceId | "",
  name: string,
): District | undefined {
  return DISTRICTS.find((d) => d.province === province && d.name === name);
}

export function provinceLabel(id: ProvinceId): string {
  return RAW[id].label;
}
