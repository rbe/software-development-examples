"
I test which notes a shelf calls related.
"
Class {
	#name : 'ShelfTest',
	#superclass : 'TestCase',
	#instVars : [
		'shelf',
		'heating',
		'valve',
		'paint',
		'tax'
	],
	#category : 'Aimee',
	#package : 'Aimee'
}

{ #category : 'running' }
ShelfTest >> setUp [

	super setUp.
	shelf := Shelf new.
	heating := Note name: 'heating' text: 'Valve behind the shelf, paint peels'.
	paint := Note name: 'paint' text: 'Paint for hall and cellar'.
	valve := Note name: 'valve' text: 'Main valve behind a mirror'.
	tax := Note name: 'tax' text: 'Letter by Friday'.
	{ heating. paint. valve. tax } do: [ :each | shelf add: each ]
]

{ #category : 'tests' }
ShelfTest >> testCommonWordsDoNotCount [

	#( 'The bike' 'The train' 'The bins' ) do: [ :each |
		shelf add: (Note name: each text: each) ].
	self assert: (shelf relatedTo: (shelf noteNamed: 'The bike')) isEmpty
]

{ #category : 'tests' }
ShelfTest >> testFindsLoners [

	self assert: shelf loners asArray equals: { tax }
]

{ #category : 'tests' }
ShelfTest >> testFindsSharedWord [

	| related |
	related := shelf relatedTo: heating.
	self assert: (related includes: valve).
	self deny: (related includes: tax).
	self deny: (related includes: heating)
]

{ #category : 'tests' }
ShelfTest >> testMostSharedWordsFirst [

	self assert: (shelf relatedTo: heating) asArray equals: { valve. paint }
]
