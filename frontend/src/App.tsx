import './App.css'

function App() {
  return (
    <div className="h-screen w-screen bg-gray-100 flex items-center justify-center">
      <div className="bg-white rounded-lg shadow-lg p-8 max-w-md">
        <h1 className="text-3xl font-bold text-gray-800 mb-4">
          Personal Agent Demo
        </h1>
        <p className="text-gray-600 mb-4">
          多人 × 多Agent 协作原型
        </p>
        <div className="flex gap-2">
          <span className="px-3 py-1 bg-blue-100 text-blue-800 rounded-full text-sm">
            React
          </span>
          <span className="px-3 py-1 bg-green-100 text-green-800 rounded-full text-sm">
            TypeScript
          </span>
          <span className="px-3 py-1 bg-purple-100 text-purple-800 rounded-full text-sm">
            Tailwind CSS
          </span>
        </div>
      </div>
    </div>
  )
}

export default App
