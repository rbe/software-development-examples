"
I hold notes and find those that belong together.
"
Class {
	#name : 'Shelf',
	#superclass : 'Object',
	#instVars : [
		'notes'
	],
	#category : 'Aimee',
	#package : 'Aimee'
}

{ #category : 'adding' }
Shelf >> add: aNote [

	notes add: aNote
]

{ #category : 'initialization' }
Shelf >> initialize [

	super initialize.
	notes := OrderedCollection new
]

{ #category : 'testing' }
Shelf >> isCommon: aWord [

	^ (notes count: [ :each | each words includes: aWord ]) > 3
]

{ #category : 'searching' }
Shelf >> loners [

	^ notes select: [ :each | (self relatedTo: each) isEmpty ]
]

{ #category : 'accessing' }
Shelf >> noteNamed: aName [

	^ notes detect: [ :each | each name = aName ]
]

{ #category : 'adding' }
Shelf >> readFolder: aFolder [

	| files |
	files := aFolder files select: [ :each | #( 'txt' 'md' ) includes: each extension ].
	(files sorted: [ :a :b | a basename <= b basename ]) do: [ :each |
		self add: (Note name: each basename text: each contents) ]
]

{ #category : 'searching' }
Shelf >> relatedTo: aNote [

	| related |
	related := notes select: [ :each |
		each ~= aNote and: [ (self wordsIn: each and: aNote) isNotEmpty ] ].
	^ related sorted: [ :a :b |
		(self wordsIn: a and: aNote) size >= (self wordsIn: b and: aNote) size ]
]

{ #category : 'searching' }
Shelf >> wordsIn: aNote and: anotherNote [

	^ (aNote words intersection: anotherNote words)
		reject: [ :each | self isCommon: each ]
]
