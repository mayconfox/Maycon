import { useState, useEffect } from "react";
import "./App.css";
import { BrowserRouter, Routes, Route, Link, useLocation } from "react-router-dom";
import axios from "axios";
import { Card } from "./components/ui/card";
import { Button } from "./components/ui/button";
import { Input } from "./components/ui/input";
import { Label } from "./components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "./components/ui/select";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "./components/ui/table";
import { Badge } from "./components/ui/badge";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "./components/ui/tabs";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from "./components/ui/dialog";
import { Alert, AlertDescription } from "./components/ui/alert";
import { Calendar } from "./components/ui/calendar";
import { Popover, PopoverContent, PopoverTrigger } from "./components/ui/popover";
import { format } from "date-fns";
import { ptBR } from "date-fns/locale";
import { Package, ShoppingCart, TrendingUp, AlertTriangle, Calendar as CalendarIcon, Plus, Scan, Upload } from "lucide-react";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

// Brazilian currency formatter
const formatCurrency = (value) => {
  return new Intl.NumberFormat('pt-BR', {
    style: 'currency',
    currency: 'BRL'
  }).format(value);
};

// Dashboard Component
const Dashboard = () => {
  const [stats, setStats] = useState(null);
  const [expiringProducts, setExpiringProducts] = useState([]);
  const [expiredProducts, setExpiredProducts] = useState([]);

  useEffect(() => {
    fetchDashboardData();
  }, []);

  const fetchDashboardData = async () => {
    try {
      const [statsRes, expiringRes, expiredRes] = await Promise.all([
        axios.get(`${API}/dashboard/stats`),
        axios.get(`${API}/dashboard/expiring-soon`),
        axios.get(`${API}/dashboard/expired`)
      ]);
      
      setStats(statsRes.data);
      setExpiringProducts(expiringRes.data);
      setExpiredProducts(expiredRes.data);
    } catch (error) {
      console.error("Error fetching dashboard data:", error);
    }
  };

  if (!stats) return <div className="p-6">Carregando...</div>;

  return (
    <div className="p-6 space-y-6">
      <h1 className="text-3xl font-bold text-gray-900">Dashboard</h1>
      
      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <Card className="p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-600">Total de Produtos</p>
              <p className="text-2xl font-bold">{stats.total_products}</p>
            </div>
            <Package className="w-8 h-8 text-blue-500" />
          </div>
        </Card>

        <Card className="p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-600">Valor do Estoque</p>
              <p className="text-2xl font-bold">{formatCurrency(stats.total_value)}</p>
            </div>
            <TrendingUp className="w-8 h-8 text-green-500" />
          </div>
        </Card>

        <Card className="p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-600">Faturamento Total</p>
              <p className="text-2xl font-bold">{formatCurrency(stats.total_revenue)}</p>
            </div>
            <ShoppingCart className="w-8 h-8 text-purple-500" />
          </div>
        </Card>

        <Card className="p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-600">Lucro Total</p>
              <p className="text-2xl font-bold text-green-600">{formatCurrency(stats.total_profit)}</p>
            </div>
            <TrendingUp className="w-8 h-8 text-green-600" />
          </div>
        </Card>
      </div>

      {/* Expiration Alerts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card className="p-6">
          <div className="flex items-center gap-2 mb-4">
            <AlertTriangle className="w-5 h-5 text-yellow-500" />
            <h3 className="text-lg font-semibold">Produtos Vencendo (6 meses)</h3>
            <Badge variant="secondary">{expiringProducts.length}</Badge>
          </div>
          <div className="space-y-2 max-h-60 overflow-y-auto">
            {expiringProducts.slice(0, 10).map((item, idx) => (
              <div key={idx} className="flex justify-between items-center p-2 bg-yellow-50 rounded">
                <span className="font-medium">{item.product.name}</span>
                <span className="text-sm text-yellow-700">{item.days_until_expiry} dias</span>
              </div>
            ))}
          </div>
        </Card>

        <Card className="p-6">
          <div className="flex items-center gap-2 mb-4">
            <AlertTriangle className="w-5 h-5 text-red-500" />
            <h3 className="text-lg font-semibold">Produtos Vencidos</h3>
            <Badge variant="destructive">{expiredProducts.length}</Badge>
          </div>
          <div className="space-y-2 max-h-60 overflow-y-auto">
            {expiredProducts.slice(0, 10).map((item, idx) => (
              <div key={idx} className="flex justify-between items-center p-2 bg-red-50 rounded">
                <span className="font-medium">{item.product.name}</span>
                <span className="text-sm text-red-700">{item.days_expired} dias vencido</span>
              </div>
            ))}
          </div>
        </Card>
      </div>
    </div>
  );
};

// Product Registration Component
const ProductRegistration = () => {
  const [formData, setFormData] = useState({
    name: '',
    barcode: '',
    category: '',
    supplier: '',
    sku: '',
    size: '',
    sale_price: '',
    image_url: ''
  });
  const [imageFile, setImageFile] = useState(null);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);

    try {
      let imageUrl = formData.image_url;

      // Upload image if file is selected
      if (imageFile) {
        const formDataUpload = new FormData();
        formDataUpload.append('file', imageFile);
        
        const uploadRes = await axios.post(`${API}/upload-image`, formDataUpload, {
          headers: { 'Content-Type': 'multipart/form-data' }
        });
        imageUrl = uploadRes.data.image_url;
      }

      const productData = {
        ...formData,
        sale_price: parseFloat(formData.sale_price) || 0,
        image_url: imageUrl
      };

      await axios.post(`${API}/products`, productData);
      
      // Reset form
      setFormData({
        name: '',
        barcode: '',
        category: '',
        supplier: '',
        sku: '',
        size: '',
        sale_price: '',
        image_url: ''
      });
      setImageFile(null);
      
      alert('Produto cadastrado com sucesso!');
    } catch (error) {
      console.error("Error creating product:", error);
      alert('Erro ao cadastrar produto');
    } finally {
      setLoading(false);
    }
  };

  const handleChange = (field, value) => {
    setFormData(prev => ({ ...prev, [field]: value }));
  };

  return (
    <div className="p-6 max-w-2xl mx-auto">
      <h1 className="text-3xl font-bold text-gray-900 mb-6">Cadastro de Produtos</h1>
      
      <Card className="p-6">
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <Label htmlFor="name">Nome do Produto *</Label>
              <Input
                id="name"
                value={formData.name}
                onChange={(e) => handleChange('name', e.target.value)}
                required
              />
            </div>

            <div>
              <Label htmlFor="barcode">Código de Barras</Label>
              <div className="flex gap-2">
                <Input
                  id="barcode"
                  value={formData.barcode}
                  onChange={(e) => handleChange('barcode', e.target.value)}
                  placeholder="Digite ou escaneie"
                />
                <Button type="button" variant="outline" size="icon">
                  <Scan className="w-4 h-4" />
                </Button>
              </div>
            </div>

            <div>
              <Label htmlFor="category">Categoria *</Label>
              <Select value={formData.category} onValueChange={(value) => handleChange('category', value)}>
                <SelectTrigger>
                  <SelectValue placeholder="Selecione a categoria" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="Cosmetics">Cosméticos</SelectItem>
                  <SelectItem value="Fitness Fashion">Moda Fitness</SelectItem>
                </SelectContent>
              </Select>
            </div>

            <div>
              <Label htmlFor="supplier">Fornecedor *</Label>
              <Input
                id="supplier"
                value={formData.supplier}
                onChange={(e) => handleChange('supplier', e.target.value)}
                required
              />
            </div>

            <div>
              <Label htmlFor="sku">SKU *</Label>
              <Input
                id="sku"
                value={formData.sku}
                onChange={(e) => handleChange('sku', e.target.value)}
                required
              />
            </div>

            <div>
              <Label htmlFor="size">Tamanho</Label>
              <Input
                id="size"
                value={formData.size}
                onChange={(e) => handleChange('size', e.target.value)}
                placeholder="Ex: 50ml, P, M, G"
              />
            </div>

            <div>
              <Label htmlFor="sale_price">Preço de Venda</Label>
              <Input
                id="sale_price"
                type="number"
                step="0.01"
                value={formData.sale_price}
                onChange={(e) => handleChange('sale_price', e.target.value)}
                placeholder="0,00"
              />
            </div>
          </div>

          <div>
            <Label>Imagem do Produto</Label>
            <div className="space-y-2">
              <div className="flex gap-2">
                <Input
                  type="file"
                  accept="image/*"
                  onChange={(e) => setImageFile(e.target.files[0])}
                  className="flex-1"
                />
                <Button type="button" variant="outline" size="icon">
                  <Upload className="w-4 h-4" />
                </Button>
              </div>
              <div className="text-sm text-gray-500">ou</div>
              <Input
                placeholder="URL da imagem"
                value={formData.image_url}
                onChange={(e) => handleChange('image_url', e.target.value)}
              />
            </div>
          </div>

          <Button type="submit" className="w-full" disabled={loading}>
            {loading ? 'Cadastrando...' : 'Cadastrar Produto'}
          </Button>
        </form>
      </Card>
    </div>
  );
};

// Stock Control Component
const StockControl = () => {
  const [activeTab, setActiveTab] = useState("purchase");
  const [products, setProducts] = useState([]);
  const [selectedProduct, setSelectedProduct] = useState('');
  const [purchaseData, setPurchaseData] = useState({
    quantity: '',
    purchase_price: '',
    expiration_date: null,
    purchase_date: null
  });
  const [saleData, setSaleData] = useState({
    quantity: '',
    sale_price: '',
    discount: ''
  });

  useEffect(() => {
    fetchProducts();
  }, []);

  const fetchProducts = async () => {
    try {
      const response = await axios.get(`${API}/products`);
      setProducts(response.data);
    } catch (error) {
      console.error("Error fetching products:", error);
    }
  };

  const handlePurchase = async (e) => {
    e.preventDefault();
    if (!selectedProduct) return;

    try {
      const data = {
        product_id: selectedProduct,
        quantity: parseInt(purchaseData.quantity),
        purchase_price: parseFloat(purchaseData.purchase_price),
        expiration_date: purchaseData.expiration_date,
        purchase_date: purchaseData.purchase_date
      };

      await axios.post(`${API}/purchases`, data);
      
      // Reset form
      setPurchaseData({
        quantity: '',
        purchase_price: '',
        expiration_date: null,
        purchase_date: null
      });
      
      // Refresh products to update stock
      fetchProducts();
      alert('Compra registrada com sucesso!');
    } catch (error) {
      console.error("Error recording purchase:", error);
      alert('Erro ao registrar compra');
    }
  };

  const handleSale = async (e) => {
    e.preventDefault();
    if (!selectedProduct) return;

    try {
      const data = {
        product_id: selectedProduct,
        quantity: parseInt(saleData.quantity),
        sale_price: parseFloat(saleData.sale_price),
        discount: parseFloat(saleData.discount) || 0
      };

      const response = await axios.post(`${API}/sales`, data);
      
      // Reset form
      setSaleData({
        quantity: '',
        sale_price: '',
        discount: ''
      });
      
      // Refresh products to update stock
      fetchProducts();
      alert(`Venda registrada! Lucro: ${formatCurrency(response.data.profit)}`);
    } catch (error) {
      console.error("Error recording sale:", error);
      alert(error.response?.data?.detail || 'Erro ao registrar venda');
    }
  };

  const selectedProductData = products.find(p => p.id === selectedProduct);

  return (
    <div className="p-6">
      <h1 className="text-3xl font-bold text-gray-900 mb-6">Controle de Estoque</h1>
      
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card className="p-6">
          <Tabs value={activeTab} onValueChange={setActiveTab}>
            <TabsList className="grid w-full grid-cols-2">
              <TabsTrigger value="purchase">Compra</TabsTrigger>
              <TabsTrigger value="sale">Venda</TabsTrigger>
            </TabsList>

            <div className="mt-4">
              <Label>Produto</Label>
              <Select value={selectedProduct} onValueChange={setSelectedProduct}>
                <SelectTrigger>
                  <SelectValue placeholder="Selecione um produto" />
                </SelectTrigger>
                <SelectContent>
                  {products.map((product) => (
                    <SelectItem key={product.id} value={product.id}>
                      {product.name} - {product.barcode || product.sku}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            <TabsContent value="purchase">
              <form onSubmit={handlePurchase} className="space-y-4">
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <Label>Quantidade</Label>
                    <Input
                      type="number"
                      value={purchaseData.quantity}
                      onChange={(e) => setPurchaseData(prev => ({...prev, quantity: e.target.value}))}
                      required
                    />
                  </div>
                  <div>
                    <Label>Preço de Compra</Label>
                    <Input
                      type="number"
                      step="0.01"
                      value={purchaseData.purchase_price}
                      onChange={(e) => setPurchaseData(prev => ({...prev, purchase_price: e.target.value}))}
                      required
                    />
                  </div>
                </div>

                <div>
                  <Label>Data de Validade (opcional)</Label>
                  <Popover>
                    <PopoverTrigger asChild>
                      <Button variant="outline" className="w-full justify-start text-left">
                        <CalendarIcon className="mr-2 h-4 w-4" />
                        {purchaseData.expiration_date ? format(purchaseData.expiration_date, "PP", { locale: ptBR }) : "Selecionar data"}
                      </Button>
                    </PopoverTrigger>
                    <PopoverContent className="w-auto p-0">
                      <Calendar
                        mode="single"
                        selected={purchaseData.expiration_date}
                        onSelect={(date) => setPurchaseData(prev => ({...prev, expiration_date: date}))}
                        initialFocus
                      />
                    </PopoverContent>
                  </Popover>
                </div>

                <Button type="submit" className="w-full">
                  Registrar Compra
                </Button>
              </form>
            </TabsContent>

            <TabsContent value="sale">
              <form onSubmit={handleSale} className="space-y-4">
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <Label>Quantidade</Label>
                    <Input
                      type="number"
                      value={saleData.quantity}
                      onChange={(e) => setSaleData(prev => ({...prev, quantity: e.target.value}))}
                      required
                    />
                  </div>
                  <div>
                    <Label>Preço de Venda</Label>
                    <Input
                      type="number"
                      step="0.01"
                      value={saleData.sale_price}
                      onChange={(e) => setSaleData(prev => ({...prev, sale_price: e.target.value}))}
                      required
                    />
                  </div>
                </div>

                <div>
                  <Label>Desconto (R$)</Label>
                  <Input
                    type="number"
                    step="0.01"
                    value={saleData.discount}
                    onChange={(e) => setSaleData(prev => ({...prev, discount: e.target.value}))}
                    placeholder="0,00"
                  />
                </div>

                <Button type="submit" className="w-full">
                  Registrar Venda
                </Button>
              </form>
            </TabsContent>
          </Tabs>
        </Card>

        {/* Product Info Card */}
        {selectedProductData && (
          <Card className="p-6">
            <h3 className="text-lg font-semibold mb-4">Informações do Produto</h3>
            <div className="space-y-2">
              <div className="flex justify-between">
                <span className="text-gray-600">Nome:</span>
                <span className="font-medium">{selectedProductData.name}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-600">Estoque:</span>
                <Badge variant={selectedProductData.total_quantity > 0 ? "default" : "destructive"}>
                  {selectedProductData.total_quantity} unidades
                </Badge>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-600">Custo Médio:</span>
                <span className="font-medium">{formatCurrency(selectedProductData.weighted_average_cost)}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-600">Preço de Venda:</span>
                <span className="font-medium">{formatCurrency(selectedProductData.sale_price)}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-600">Valor Total em Estoque:</span>
                <span className="font-medium text-green-600">
                  {formatCurrency(selectedProductData.total_quantity * selectedProductData.weighted_average_cost)}
                </span>
              </div>
            </div>
          </Card>
        )}
      </div>
    </div>
  );
};

// Products List Component
const ProductsList = () => {
  const [products, setProducts] = useState([]);

  useEffect(() => {
    fetchProducts();
  }, []);

  const fetchProducts = async () => {
    try {
      const response = await axios.get(`${API}/products`);
      setProducts(response.data);
    } catch (error) {
      console.error("Error fetching products:", error);
    }
  };

  return (
    <div className="p-6">
      <h1 className="text-3xl font-bold text-gray-900 mb-6">Lista de Produtos</h1>
      
      <Card>
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Nome</TableHead>
              <TableHead>Categoria</TableHead>
              <TableHead>SKU</TableHead>
              <TableHead>Estoque</TableHead>
              <TableHead>Custo Médio</TableHead>
              <TableHead>Preço de Venda</TableHead>
              <TableHead>Valor Total</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {products.map((product) => (
              <TableRow key={product.id}>
                <TableCell className="font-medium">{product.name}</TableCell>
                <TableCell>{product.category}</TableCell>
                <TableCell>{product.sku}</TableCell>
                <TableCell>
                  <Badge variant={product.total_quantity > 0 ? "default" : "destructive"}>
                    {product.total_quantity}
                  </Badge>
                </TableCell>
                <TableCell>{formatCurrency(product.weighted_average_cost)}</TableCell>
                <TableCell>{formatCurrency(product.sale_price)}</TableCell>
                <TableCell className="text-green-600 font-medium">
                  {formatCurrency(product.total_quantity * product.weighted_average_cost)}
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </Card>
    </div>
  );
};

// Navigation Component
const Navigation = () => {
  const location = useLocation();
  
  const navItems = [
    { path: '/', label: 'Dashboard', icon: TrendingUp },
    { path: '/products', label: 'Cadastro', icon: Plus },
    { path: '/stock', label: 'Estoque', icon: Package },
    { path: '/list', label: 'Produtos', icon: Package },
  ];

  return (
    <nav className="bg-white shadow-lg border-r">
      <div className="px-4 py-6">
        <h1 className="text-xl font-bold text-gray-900">Sistema de Estoque</h1>
      </div>
      <div className="px-2">
        {navItems.map((item) => {
          const Icon = item.icon;
          const isActive = location.pathname === item.path;
          
          return (
            <Link
              key={item.path}
              to={item.path}
              className={`flex items-center gap-3 px-4 py-3 rounded-lg mb-2 transition-colors ${
                isActive 
                  ? 'bg-blue-50 text-blue-700 border-r-2 border-blue-700' 
                  : 'text-gray-600 hover:bg-gray-50'
              }`}
            >
              <Icon className="w-5 h-5" />
              {item.label}
            </Link>
          );
        })}
      </div>
    </nav>
  );
};

// Main App Component
function App() {
  return (
    <div className="App bg-gray-50 min-h-screen">
      <BrowserRouter>
        <div className="flex">
          <div className="w-64 min-h-screen">
            <Navigation />
          </div>
          <div className="flex-1">
            <Routes>
              <Route path="/" element={<Dashboard />} />
              <Route path="/products" element={<ProductRegistration />} />
              <Route path="/stock" element={<StockControl />} />
              <Route path="/list" element={<ProductsList />} />
            </Routes>
          </div>
        </div>
      </BrowserRouter>
    </div>
  );
}

export default App;