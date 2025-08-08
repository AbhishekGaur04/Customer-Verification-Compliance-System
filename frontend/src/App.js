import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { AlertTriangle, Users, Flag, Shield, TrendingUp, MapPin, Clock, DollarSign } from 'lucide-react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from './components/ui/card';
import { Badge } from './components/ui/badge';
import { Button } from './components/ui/button';
import { Tabs, TabsContent, TabsList, TabsTrigger } from './components/ui/tabs';
import { Alert, AlertDescription } from './components/ui/alert';
import { Input } from './components/ui/input';
import { Label } from './components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from './components/ui/select';
import { Textarea } from './components/ui/textarea';
import './App.css';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

function App() {
  const [dashboardData, setDashboardData] = useState(null);
  const [customers, setCustomers] = useState([]);
  const [transactions, setTransactions] = useState([]);
  const [flags, setFlags] = useState([]);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState('dashboard');

  // Form states
  const [newCustomer, setNewCustomer] = useState({
    name: '',
    email: '',
    customer_type: 'individual'
  });

  const [newTransaction, setNewTransaction] = useState({
    customer_id: '',
    amount: '',
    location: { lat: '', lon: '' },
    description: ''
  });

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      setLoading(true);
      const [dashboardRes, customersRes, transactionsRes, flagsRes] = await Promise.all([
        axios.get(`${API}/compliance/dashboard`),
        axios.get(`${API}/customers`),
        axios.get(`${API}/transactions`),
        axios.get(`${API}/compliance/flags`)
      ]);

      setDashboardData(dashboardRes.data);
      setCustomers(customersRes.data);
      setTransactions(transactionsRes.data);
      setFlags(flagsRes.data);
    } catch (error) {
      console.error('Error fetching data:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleCreateCustomer = async (e) => {
    e.preventDefault();
    try {
      await axios.post(`${API}/customers`, newCustomer);
      setNewCustomer({ name: '', email: '', customer_type: 'individual' });
      fetchData();
    } catch (error) {
      console.error('Error creating customer:', error);
    }
  };

  const handleCreateTransaction = async (e) => {
    e.preventDefault();
    try {
      const transactionData = {
        ...newTransaction,
        amount: parseFloat(newTransaction.amount),
        location: {
          lat: parseFloat(newTransaction.location.lat),
          lon: parseFloat(newTransaction.location.lon)
        }
      };
      await axios.post(`${API}/transactions`, transactionData);
      setNewTransaction({
        customer_id: '',
        amount: '',
        location: { lat: '', lon: '' },
        description: ''
      });
      fetchData();
    } catch (error) {
      console.error('Error creating transaction:', error);
    }
  };

  const handleSuspendCustomer = async (customerId) => {
    try {
      await axios.put(`${API}/customers/${customerId}/status`, null, {
        params: { status: 'suspended' }
      });
      fetchData();
    } catch (error) {
      console.error('Error suspending customer:', error);
    }
  };

  const handleResolveFlag = async (flagId) => {
    try {
      await axios.put(`${API}/compliance/flags/${flagId}/resolve`, {
        status: 'resolved',
        resolved_by: 'Compliance Officer'
      });
      fetchData();
    } catch (error) {
      console.error('Error resolving flag:', error);
    }
  };

  const getSeverityColor = (severity) => {
    const colors = {
      low: 'bg-green-100 text-green-800',
      medium: 'bg-yellow-100 text-yellow-800',
      high: 'bg-orange-100 text-orange-800',
      critical: 'bg-red-100 text-red-800'
    };
    return colors[severity] || 'bg-gray-100 text-gray-800';
  };

  const getStatusColor = (status) => {
    const colors = {
      active: 'bg-green-100 text-green-800',
      suspended: 'bg-red-100 text-red-800',
      under_review: 'bg-yellow-100 text-yellow-800'
    };
    return colors[status] || 'bg-gray-100 text-gray-800';
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-slate-50 to-slate-100 flex items-center justify-center">
        <div className="text-center">
          <Shield className="w-12 h-12 text-blue-600 animate-pulse mx-auto mb-4" />
          <p className="text-slate-600">Loading compliance dashboard...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 to-slate-100">
      {/* Header */}
      <header className="bg-white shadow-sm border-b">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center h-16">
            <div className="flex items-center">
              <Shield className="w-8 h-8 text-blue-600 mr-3" />
              <h1 className="text-xl font-bold text-gray-900">Compliance Control Center</h1>
            </div>
            <div className="flex items-center space-x-4">
              <Badge variant="outline" className="bg-green-50 text-green-700">
                System Active
              </Badge>
            </div>
          </div>
        </div>
      </header>

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <Tabs value={activeTab} onValueChange={setActiveTab} className="space-y-6">
          <TabsList className="grid w-full grid-cols-4 lg:w-1/2">
            <TabsTrigger value="dashboard">Dashboard</TabsTrigger>
            <TabsTrigger value="customers">Customers</TabsTrigger>
            <TabsTrigger value="transactions">Transactions</TabsTrigger>
            <TabsTrigger value="flags">Flags</TabsTrigger>
          </TabsList>

          {/* Dashboard Tab */}
          <TabsContent value="dashboard" className="space-y-6">
            {/* Summary Cards */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
              <Card className="bg-gradient-to-r from-blue-500 to-blue-600 text-white">
                <CardContent className="p-6">
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="text-blue-100 text-sm font-medium">Total Customers</p>
                      <p className="text-2xl font-bold">{dashboardData?.summary.total_customers || 0}</p>
                    </div>
                    <Users className="w-8 h-8 text-blue-200" />
                  </div>
                </CardContent>
              </Card>

              <Card className="bg-gradient-to-r from-red-500 to-red-600 text-white">
                <CardContent className="p-6">
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="text-red-100 text-sm font-medium">Active Flags</p>
                      <p className="text-2xl font-bold">{dashboardData?.summary.active_flags || 0}</p>
                    </div>
                    <Flag className="w-8 h-8 text-red-200" />
                  </div>
                </CardContent>
              </Card>

              <Card className="bg-gradient-to-r from-orange-500 to-orange-600 text-white">
                <CardContent className="p-6">
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="text-orange-100 text-sm font-medium">Suspended</p>
                      <p className="text-2xl font-bold">{dashboardData?.summary.suspended_customers || 0}</p>
                    </div>
                    <AlertTriangle className="w-8 h-8 text-orange-200" />
                  </div>
                </CardContent>
              </Card>

              <Card className="bg-gradient-to-r from-green-500 to-green-600 text-white">
                <CardContent className="p-6">
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="text-green-100 text-sm font-medium">Compliance Score</p>
                      <p className="text-2xl font-bold">{dashboardData?.summary.compliance_score || 0}%</p>
                    </div>
                    <TrendingUp className="w-8 h-8 text-green-200" />
                  </div>
                </CardContent>
              </Card>
            </div>

            {/* Recent Flags */}
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center">
                  <Flag className="w-5 h-5 mr-2 text-red-500" />
                  Recent Compliance Flags
                </CardTitle>
                <CardDescription>Latest suspicious activities detected by the system</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  {dashboardData?.recent_flags?.length > 0 ? (
                    dashboardData.recent_flags.map((flag) => (
                      <Alert key={flag.id} className="border-l-4 border-l-red-500">
                        <AlertTriangle className="h-4 w-4" />
                        <AlertDescription>
                          <div className="flex justify-between items-start">
                            <div>
                              <p className="font-medium">{flag.description}</p>
                              <p className="text-sm text-gray-500 mt-1">
                                Customer ID: {flag.customer_id} • {new Date(flag.created_at).toLocaleString()}
                              </p>
                            </div>
                            <div className="flex items-center space-x-2">
                              <Badge className={getSeverityColor(flag.severity)}>
                                {flag.severity}
                              </Badge>
                              <Button
                                size="sm"
                                variant="outline"
                                onClick={() => handleResolveFlag(flag.id)}
                              >
                                Resolve
                              </Button>
                            </div>
                          </div>
                        </AlertDescription>
                      </Alert>
                    ))
                  ) : (
                    <p className="text-gray-500 text-center py-8">No active flags</p>
                  )}
                </div>
              </CardContent>
            </Card>
          </TabsContent>

          {/* Customers Tab */}
          <TabsContent value="customers" className="space-y-6">
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              {/* Add Customer Form */}
              <Card>
                <CardHeader>
                  <CardTitle>Add Customer</CardTitle>
                  <CardDescription>Register a new customer for monitoring</CardDescription>
                </CardHeader>
                <CardContent>
                  <form onSubmit={handleCreateCustomer} className="space-y-4">
                    <div>
                      <Label htmlFor="name">Name</Label>
                      <Input
                        id="name"
                        value={newCustomer.name}
                        onChange={(e) => setNewCustomer({...newCustomer, name: e.target.value})}
                        required
                      />
                    </div>
                    <div>
                      <Label htmlFor="email">Email</Label>
                      <Input
                        id="email"
                        type="email"
                        value={newCustomer.email}
                        onChange={(e) => setNewCustomer({...newCustomer, email: e.target.value})}
                        required
                      />
                    </div>
                    <div>
                      <Label htmlFor="type">Customer Type</Label>
                      <Select
                        value={newCustomer.customer_type}
                        onValueChange={(value) => setNewCustomer({...newCustomer, customer_type: value})}
                      >
                        <SelectTrigger>
                          <SelectValue />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="individual">Individual</SelectItem>
                          <SelectItem value="business">Business</SelectItem>
                        </SelectContent>
                      </Select>
                    </div>
                    <Button type="submit" className="w-full">Add Customer</Button>
                  </form>
                </CardContent>
              </Card>

              {/* Customers List */}
              <Card className="lg:col-span-2">
                <CardHeader>
                  <CardTitle>Customer Directory</CardTitle>
                  <CardDescription>Manage and monitor customer accounts</CardDescription>
                </CardHeader>
                <CardContent>
                  <div className="space-y-4">
                    {customers.map((customer) => (
                      <div key={customer.id} className="flex items-center justify-between p-4 border rounded-lg">
                        <div>
                          <p className="font-medium">{customer.name}</p>
                          <p className="text-sm text-gray-500">{customer.email}</p>
                          <div className="flex items-center space-x-2 mt-2">
                            <Badge variant="outline">
                              {customer.customer_type}
                            </Badge>
                            <Badge className={getStatusColor(customer.status)}>
                              {customer.status}
                            </Badge>
                          </div>
                        </div>
                        <div className="flex items-center space-x-2">
                          {customer.status === 'active' && (
                            <Button
                              variant="destructive"
                              size="sm"
                              onClick={() => handleSuspendCustomer(customer.id)}
                            >
                              Suspend
                            </Button>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                </CardContent>
              </Card>
            </div>
          </TabsContent>

          {/* Transactions Tab */}
          <TabsContent value="transactions" className="space-y-6">
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              {/* Add Transaction Form */}
              <Card>
                <CardHeader>
                  <CardTitle>Log Transaction</CardTitle>
                  <CardDescription>Record a new transaction for analysis</CardDescription>
                </CardHeader>
                <CardContent>
                  <form onSubmit={handleCreateTransaction} className="space-y-4">
                    <div>
                      <Label htmlFor="customer">Customer</Label>
                      <Select
                        value={newTransaction.customer_id}
                        onValueChange={(value) => setNewTransaction({...newTransaction, customer_id: value})}
                      >
                        <SelectTrigger>
                          <SelectValue placeholder="Select customer" />
                        </SelectTrigger>
                        <SelectContent>
                          {customers.map((customer) => (
                            <SelectItem key={customer.id} value={customer.id}>
                              {customer.name}
                            </SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    </div>
                    <div>
                      <Label htmlFor="amount">Amount</Label>
                      <Input
                        id="amount"
                        type="number"
                        step="0.01"
                        value={newTransaction.amount}
                        onChange={(e) => setNewTransaction({...newTransaction, amount: e.target.value})}
                        required
                      />
                    </div>
                    <div className="grid grid-cols-2 gap-2">
                      <div>
                        <Label htmlFor="lat">Latitude</Label>
                        <Input
                          id="lat"
                          type="number"
                          step="0.000001"
                          placeholder="40.7128"
                          value={newTransaction.location.lat}
                          onChange={(e) => setNewTransaction({
                            ...newTransaction,
                            location: {...newTransaction.location, lat: e.target.value}
                          })}
                          required
                        />
                      </div>
                      <div>
                        <Label htmlFor="lon">Longitude</Label>
                        <Input
                          id="lon"
                          type="number"
                          step="0.000001"
                          placeholder="-74.0060"
                          value={newTransaction.location.lon}
                          onChange={(e) => setNewTransaction({
                            ...newTransaction,
                            location: {...newTransaction.location, lon: e.target.value}
                          })}
                          required
                        />
                      </div>
                    </div>
                    <div>
                      <Label htmlFor="description">Description</Label>
                      <Textarea
                        id="description"
                        value={newTransaction.description}
                        onChange={(e) => setNewTransaction({...newTransaction, description: e.target.value})}
                        placeholder="Transaction details..."
                      />
                    </div>
                    <Button type="submit" className="w-full">Log Transaction</Button>
                  </form>
                </CardContent>
              </Card>

              {/* Transactions List */}
              <Card className="lg:col-span-2">
                <CardHeader>
                  <CardTitle>Transaction History</CardTitle>
                  <CardDescription>Monitor all customer transactions</CardDescription>
                </CardHeader>
                <CardContent>
                  <div className="space-y-4">
                    {transactions.map((transaction) => {
                      const customer = customers.find(c => c.id === transaction.customer_id);
                      return (
                        <div key={transaction.id} className={`p-4 border rounded-lg ${transaction.is_flagged ? 'border-red-200 bg-red-50' : ''}`}>
                          <div className="flex items-center justify-between">
                            <div>
                              <p className="font-medium">${transaction.amount.toLocaleString()}</p>
                              <p className="text-sm text-gray-500">{customer?.name || 'Unknown Customer'}</p>
                              <p className="text-sm text-gray-500">{transaction.description}</p>
                            </div>
                            <div className="text-right">
                              <div className="flex items-center space-x-2 mb-2">
                                {transaction.is_flagged && (
                                  <Badge variant="destructive">Flagged</Badge>
                                )}
                                <div className="flex items-center text-gray-500">
                                  <MapPin className="w-4 h-4 mr-1" />
                                  <span className="text-sm">
                                    {transaction.location.lat.toFixed(3)}, {transaction.location.lon.toFixed(3)}
                                  </span>
                                </div>
                              </div>
                              <div className="flex items-center text-gray-500">
                                <Clock className="w-4 h-4 mr-1" />
                                <span className="text-sm">
                                  {new Date(transaction.timestamp).toLocaleString()}
                                </span>
                              </div>
                            </div>
                          </div>
                        </div>
                      );
                    })}
                  </div>
                </CardContent>
              </Card>
            </div>
          </TabsContent>

          {/* Flags Tab */}
          <TabsContent value="flags" className="space-y-6">
            <Card>
              <CardHeader>
                <CardTitle>Compliance Flags</CardTitle>
                <CardDescription>Review and manage suspicious activity alerts</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  {flags.filter(flag => flag.status === 'active').map((flag) => {
                    const customer = customers.find(c => c.id === flag.customer_id);
                    return (
                      <Alert key={flag.id} className="border-l-4 border-l-red-500">
                        <AlertTriangle className="h-4 w-4" />
                        <AlertDescription>
                          <div className="flex justify-between items-start">
                            <div className="flex-1">
                              <div className="flex items-center space-x-2 mb-2">
                                <Badge className={getSeverityColor(flag.severity)}>
                                  {flag.severity}
                                </Badge>
                                <Badge variant="outline">
                                  {flag.flag_type}
                                </Badge>
                              </div>
                              <p className="font-medium">{flag.description}</p>
                              <div className="text-sm text-gray-500 mt-2 space-y-1">
                                <p>Customer: {customer?.name || 'Unknown'} ({flag.customer_id})</p>
                                <p>Detected: {new Date(flag.created_at).toLocaleString()}</p>
                                {flag.transaction_id && <p>Transaction ID: {flag.transaction_id}</p>}
                              </div>
                            </div>
                            <div className="flex items-center space-x-2 ml-4">
                              <Button
                                size="sm"
                                variant="outline"
                                onClick={() => handleResolveFlag(flag.id)}
                              >
                                Resolve
                              </Button>
                              <Button
                                size="sm"
                                variant="destructive"
                                onClick={() => handleSuspendCustomer(flag.customer_id)}
                              >
                                Suspend Customer
                              </Button>
                            </div>
                          </div>
                        </AlertDescription>
                      </Alert>
                    );
                  })}
                  {flags.filter(flag => flag.status === 'active').length === 0 && (
                    <div className="text-center py-8">
                      <Shield className="w-12 h-12 text-green-500 mx-auto mb-4" />
                      <p className="text-gray-500">No active compliance flags</p>
                      <p className="text-sm text-gray-400">All customer activities are within normal parameters</p>
                    </div>
                  )}
                </div>
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      </div>
    </div>
  );
}

export default App;