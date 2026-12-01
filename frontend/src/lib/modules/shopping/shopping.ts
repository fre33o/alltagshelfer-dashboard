export type Category =
	| 'produce'
	| 'bakery'
	| 'meat'
	| 'dairy'
	| 'frozen'
	| 'grains'
	| 'pantry'
	| 'snacks'
	| 'drinks'
	| 'household'
	| 'care'
	| 'pets'
	| 'garden'
	| 'other';

export type ShopList = {
	id: string;
	name: string;
	private: boolean;
	icon: string | null;
	template: string;
	custom_route: boolean;
	route: Category[];
	open?: number;
};

export type Item = { id: string; name: string; note: string; open: boolean; category: Category; bought: number | null };

// Emoji per category (drawn by the phone, no icon files needed)
export const CAT_ICON: Record<Category, string> = {
	produce: '🥕',
	bakery: '🥖',
	meat: '🥩',
	dairy: '🧀',
	frozen: '🧊',
	grains: '🍝',
	pantry: '🫙',
	snacks: '🍫',
	drinks: '🧃',
	household: '🧻',
	care: '🧴',
	pets: '🐾',
	garden: '🌱',
	other: '🛒'
};

export const LIST_ICONS = ['🛒', '🏪', '🥖', '💊', '🧴', '🍷', '🐾', '🌱', '🔨', '🎁'];
